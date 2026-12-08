"""Generate an API key and the SHA-256 hash to put in GRIDCAST_API_KEY_HASHES.

Usage: python scripts/gen_api_key.py <name>
The key is shown once: give it to the client (Flutter, Node-RED); only the hash is configured server-side.
"""

import hashlib
import secrets
import sys

name = sys.argv[1] if len(sys.argv) > 1 else "client"
key = "gc_" + secrets.token_urlsafe(32)
print(f"API key (give to the client, shown once): {key}")
print(f"Hash entry for GRIDCAST_API_KEY_HASHES:   {name}:{hashlib.sha256(key.encode()).hexdigest()}")
