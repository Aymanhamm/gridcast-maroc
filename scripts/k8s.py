"""Kubernetes (kind) helper for the GridCast demo. Every command it runs is printed first.

    python scripts/k8s.py up          # create the kind cluster (k8s/kind-config.yaml)
    python scripts/k8s.py build       # build gridcast/api:v1, :v2 and :broken
    python scripts/k8s.py load        # copy the images into the kind node
    python scripts/k8s.py secret      # Secret gridcast-api-keys from GRIDCAST_API_KEY_HASHES in .env
    python scripts/k8s.py deploy      # kubectl apply -k k8s/ and wait for the rollout
    python scripts/k8s.py all         # up + build + load + deploy (secret included)
    python scripts/k8s.py release v2  # rolling update to gridcast/api:v2
    python scripts/k8s.py broken      # release api:broken, watch it stall, then roll back
    python scripts/k8s.py rollback    # kubectl rollout undo, only if the release is unhealthy (--force: always)
    python scripts/k8s.py status      # pods, rollout history, endpoint
    python scripts/k8s.py down        # delete the cluster

Settings: params.yaml > kubernetes. MLflow must be running (make mlflow-up): pods load the champions from it.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from gridcast.config import load_params  # noqa: E402

K = load_params()["kubernetes"]
NS, DEP = K["namespace"], K["deployment"]


def run(cmd: list[str], check: bool = True, capture: bool = False, input: str | None = None):
    print("$", " ".join(shlex.quote(c) for c in cmd), flush=True)
    proc = subprocess.run(cmd, cwd=ROOT, text=True, input=input,
                          stdout=subprocess.PIPE if capture else None, stderr=subprocess.PIPE if capture else None)
    if check and proc.returncode != 0:
        if capture:
            sys.stderr.write(proc.stderr or "")
        sys.exit(f"command failed (exit {proc.returncode})")
    return proc


def kubectl(*args: str, **kw):
    return run(["kubectl", "--context", f"kind-{K['cluster']}", *args], **kw)


def image(tag: str) -> str:
    return f"{K['image']}:{tag}"


def cmd_up(_):
    clusters = run(["kind", "get", "clusters"], capture=True, check=False).stdout.split()
    if K["cluster"] in clusters:
        print(f"cluster {K['cluster']} already exists")
        return
    run(["kind", "create", "cluster", "--config", K["kind_config"], "--wait", "120s"])


def cmd_build(_):
    for tag in K["tags"]:
        args = ["docker", "build", "-f", "docker/Dockerfile.api", "-t", image(tag), "--build-arg", f"IMAGE_TAG={tag}"]
        if tag == "broken":
            args += ["--build-arg", "SIMULATE_BROKEN=true"]
        run(args + ["."])


def cmd_load(_):
    for tag in K["tags"]:
        run(["kind", "load", "docker-image", image(tag), "--name", K["cluster"]])


def _env_value(name: str) -> str:
    if os.environ.get(name):
        return os.environ[name]
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith(f"{name}="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    sys.exit(f"{name} not found in the environment or in .env (see .env.example and scripts/gen_api_key.py)")


def cmd_secret(_):
    hashes = _env_value("GRIDCAST_API_KEY_HASHES")
    kubectl("apply", "-f", "k8s/namespace.yaml")
    # passed on stdin: idempotent, and the value never appears on a command line or in a file
    manifest = json.dumps({"apiVersion": "v1", "kind": "Secret", "type": "Opaque",
                           "metadata": {"name": K["api_secret"], "namespace": NS},
                           "data": {"GRIDCAST_API_KEY_HASHES": base64.b64encode(hashes.encode()).decode()}})
    kubectl("apply", "-f", "-", input=manifest)


def wait_rollout(timeout: int) -> bool:
    return kubectl("-n", NS, "rollout", "status", f"deployment/{DEP}", f"--timeout={timeout}s",
                   check=False).returncode == 0


def cmd_deploy(_):
    cmd_secret(None)
    kubectl("apply", "-k", "k8s/")
    ok = wait_rollout(K["rollout_timeout_s"])
    cmd_status(None)
    if not ok:
        sys.exit("rollout not finished: kubectl -n gridcast describe pods / logs")


def set_release(tag: str):
    kubectl("-n", NS, "set", "image", f"deployment/{DEP}", f"{K['container']}={image(tag)}")
    kubectl("-n", NS, "annotate", f"deployment/{DEP}", f"kubernetes.io/change-cause=release gridcast/api:{tag}",
            "--overwrite")


def cmd_release(a):
    set_release(a.tag)
    ok = wait_rollout(K["rollout_timeout_s"])
    cmd_status(None)
    if not ok:
        sys.exit(f"release {a.tag} did not become ready; roll back with: python scripts/k8s.py rollback")


def cmd_broken(_):
    set_release("broken")
    print(f"\nwatching the broken release for {K['broken_timeout_s']} s "
          "(maxUnavailable=0: the 2 old pods keep serving)", flush=True)
    end = time.time() + K["broken_timeout_s"]
    while time.time() < end:
        kubectl("-n", NS, "get", "pods", "-l", "app=gridcast-api", "--no-headers",
                "-o", "custom-columns=POD:.metadata.name,IMAGE:.spec.containers[0].image,"
                      "READY:.status.containerStatuses[0].ready", check=False)
        time.sleep(15)
    ok = wait_rollout(5)
    print(f"\nrollout finished: {ok} (expected: False, the new pod never passes /ready)\n", flush=True)
    cmd_rollback(None)


def current_image() -> str:
    return kubectl("-n", NS, "get", f"deployment/{DEP}", "-o", "jsonpath={.spec.template.spec.containers[0].image}",
                   capture=True, check=False).stdout.strip()


def cmd_rollback(a):
    # Idempotent: `broken` already rolls back, and a second `rollout undo` would undo that rollback and bring the broken
    # image back. Only roll back a release that is not healthy, unless --force (e.g. to go back from a healthy v2 to v1).
    img = current_image()
    if not getattr(a, "force", False) and not img.endswith(":broken") and wait_rollout(5):
        print(f"\ncurrent release {img} is healthy: nothing to roll back (use --force to undo it anyway)\n", flush=True)
        cmd_status(None)
        return
    kubectl("-n", NS, "rollout", "undo", f"deployment/{DEP}")
    ok = wait_rollout(K["rollout_timeout_s"])
    cmd_status(None)
    if not ok:
        sys.exit("rollback not finished")


def cmd_status(_):
    kubectl("-n", NS, "get", "deploy,pods,svc", "-o", "wide", check=False)
    kubectl("-n", NS, "rollout", "history", f"deployment/{DEP}", check=False)
    print(f"API: {K['base_url']}  (docs: {K['base_url']}/docs)")


def cmd_down(_):
    run(["kind", "delete", "cluster", "--name", K["cluster"]])


def cmd_all(a):
    for step in (cmd_up, cmd_build, cmd_load, cmd_deploy):
        step(a)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in [("up", cmd_up), ("build", cmd_build), ("load", cmd_load), ("secret", cmd_secret),
                     ("deploy", cmd_deploy), ("all", cmd_all), ("broken", cmd_broken),
                     ("status", cmd_status), ("down", cmd_down)]:
        sub.add_parser(name).set_defaults(fn=fn)
    rb = sub.add_parser("rollback")
    rb.add_argument("--force", action="store_true", help="undo the current release even if it is healthy")
    rb.set_defaults(fn=cmd_rollback)
    rel = sub.add_parser("release")
    rel.add_argument("tag")
    rel.set_defaults(fn=cmd_release)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
