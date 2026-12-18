"""Write the read-aloud script of each slide into the deck's speaker notes.

Usage: python notes_lecture.py <deck.pptx>
The deck is modified in place; slides keep their content, only notes change.
"""
import sys

from pptx import Presentation

SCRIPTS = [
    # 1 Title
    "Bonjour. Je vous présente GridCast Maroc : une plateforme qui prévoit, la veille, "
    "la consommation électrique de demain, heure par heure, pour sept séries marocaines. "
    "Mais le vrai sujet, c'est la chaîne MLOps autour du modèle : de la donnée jusqu'à "
    "l'alerte envoyée à l'exploitant.",
    # 2 Problem
    "Le gestionnaire du réseau doit produire exactement ce qui sera consommé. "
    "La veille, il lui faut donc vingt-quatre valeurs, une par heure. "
    "S'il prévoit trop, il gaspille ; s'il prévoit trop peu, il risque le délestage. "
    "On travaille sur sept séries, avec un seul portable, sans GPU ni cloud. "
    "Et le défi n'est pas d'entraîner un modèle une fois : c'est de le garder bon en production.",
    # 3 MLOps loop
    "Ce schéma montre l'idée du projet : le MLOps est une boucle. "
    "Les données sont versionnées, l'entraînement est tracé, le modèle est validé, "
    "déployé, servi, puis surveillé. Quand ses erreurs augmentent, la boucle le réentraîne, "
    "et ne le remplace que si le nouveau est meilleur. "
    "C'est ce qu'on appelle CI, CD et CT : l'intégration continue, avec les tests et les contrôles automatiques ; "
    "le déploiement continu, sans coupure ; et l'entraînement continu, quand les données changent.",
    # 4 Architecture
    "Voici l'architecture complète. En haut, de gauche à droite : les données, le pipeline DVC, "
    "MLflow, les contrôles de qualité, puis l'API servie par Docker et Kubernetes, utilisée par "
    "l'application Flutter et par Node-RED. En bas, la boucle de surveillance : un simulateur "
    "fait arriver les données, on mesure la dérive, et Prefect relance l'entraînement.",
    # 5 Seven series
    "Nos données : sept séries venant de trois sources. Trois postes de Tétouan en 2017, "
    "trois villes du Sud saharien entre 2022 et 2024, et Marrakech en 2023. "
    "Les unités sont différentes, kilowatts ou ampères, donc on mesure l'erreur en pourcentage. "
    "On y ajoute la météo heure par heure de chaque ville : température, humidité et vent.",
    # 6 No leakage
    "Une règle stricte : on n'utilise que ce qu'on connaît la veille. "
    "Sur cette frise, demain, J plus un, est inconnu. On utilise donc la consommation de la veille "
    "et celle de la semaine passée, à la même heure. Tous les retards font au moins vingt-quatre heures, "
    "et la météo de demain est une prévision. Un test automatique le vérifie.",
    # 7 DVC
    "DVC rend le pipeline reproductible. Il enchaîne six étapes : nettoyage, météo, préparation, "
    "variables, entraînement et évaluation. Si un paramètre change, seules les étapes concernées "
    "sont relancées. Et avec trois commandes, n'importe qui retrouve exactement le même modèle.",
    # 8 Orange
    "Avant de coder, on a exploré les données avec Orange, sans écrire de code. "
    "À gauche, le workflow ; à droite, ce qu'il produit : les statistiques, les distributions, "
    "les nuages de points et une première comparaison de modèles. "
    "Orange sert à comprendre ; Python, DVC et MLflow servent à produire.",
    # 9 What the data taught
    "Ces quatre graphiques résument ce qu'Orange nous a appris. "
    "La consommation d'hier prédit très bien celle d'aujourd'hui : on utilise donc un retard de vingt-quatre heures. "
    "L'effet de la température n'est pas linéaire. La courbe journalière a un creux la nuit et un pic le soir. "
    "Et les retards sont corrélés entre eux, d'où la régularisation Ridge.",
    # 10 Orange Test and Score
    "Ici, le tableau de comparaison d'Orange. On apprend de janvier à septembre et on teste "
    "d'octobre à décembre, sans jamais mélanger passé et futur. "
    "Résultat : la régression linéaire gagne avec 3,16 % d'erreur, devant la Random Forest et le kNN. "
    "Le modèle simple suffit quand les bonnes variables sont là.",
    # 11 Backtest
    "Pour tester sérieusement, on compare quatre candidats : la référence naïve, Ridge, FLAML et H2O. "
    "Le schéma montre le backtest glissant : à chaque tour, on entraîne sur le passé et on teste "
    "sur le mois suivant, six fois de suite. L'erreur est la MAPE, l'erreur moyenne en pourcentage.",
    # 12 Results
    "Le graphique compare, pour chaque série, la référence naïve et le meilleur modèle. "
    "Tous les modèles font mieux : de vingt à quarante-six pour cent d'erreur en moins. "
    "La meilleure prévision atteint 3,5 % d'erreur, sur Tétouan Quads.",
    # 13 MLflow
    "MLflow est la mémoire du projet. La capture montre le registre : le modèle de Tétouan Quads, "
    "ses versions, et ses informations, comme la date des données et le score. "
    "Deux étiquettes : champion, le modèle servi par l'API, et challenger, le nouveau candidat. "
    "Depuis une prévision, on remonte jusqu'au code et aux données qui l'ont produite.",
    # 14 Gates
    "Un nouveau modèle ne remplace l'ancien que s'il passe trois contrôles : "
    "il doit faire mieux que le champion, battre la référence naïve d'au moins dix pour cent, "
    "et répondre en moins de cent millisecondes. Le tableau montre un cas réel : "
    "Quads et Smir sont promus ; pour Boussafou, le nouveau modèle est moins bon, donc l'ancien reste.",
    # 15 Prefect
    "Prefect fait tourner la boucle tout seul. Chaque jour, il vérifie si le modèle se trompe "
    "plus que d'habitude. Chaque semaine, ou dès qu'une dérive apparaît, il réentraîne, "
    "contrôle et promeut. La capture montre ces exécutions dans l'interface de Prefect.",
    # 16 API
    "L'API FastAPI sert les prévisions. Sur la capture du terminal : la route ready confirme "
    "que les sept modèles sont chargés, et la route forecast renvoie les vingt-quatre valeurs "
    "avec la version du modèle utilisé. L'accès est protégé par une clé, "
    "limitée à soixante requêtes par minute.",
    # 17 Kubernetes
    "Sur Kubernetes, l'API tourne sur deux pods. C'est le déploiement continu : pour une mise à jour, un nouveau pod démarre, "
    "et l'ancien n'est arrêté que quand le nouveau est prêt. On l'a mesuré : "
    "zéro erreur sur 3 652 requêtes. Et avec une image volontairement cassée, "
    "le retour arrière s'est fait sans aucune erreur non plus.",
    # 18 Drift
    "En production, le monde change et le modèle vieillit. On parle de dérive quand l'erreur "
    "des sept derniers jours dépasse une fois et demie l'erreur normale du modèle. "
    "Pour le tester, on rejoue l'année 2017 semaine par semaine, et on simule une canicule : "
    "plus six degrés et plus dix-huit pour cent de consommation.",
    # 19 Heatwave
    "Voici le résultat de la canicule simulée. Le graphique montre l'erreur de chaque série "
    "par rapport à son seuil. La dérive est détectée, le réentraînement se lance seul, "
    "Quads et Smir reçoivent un nouveau modèle, et Boussafou garde l'ancien, "
    "parce que le nouveau n'était pas meilleur.",
    # 20 Demo
    "Voici l'application, en version web et Android. Je choisis une série, je laisse la date "
    "pour demain, et je demande la prévision. On obtient la courbe des vingt-quatre heures, "
    "le pic de la journée, l'alerte si le pic est trop haut, et la version du modèle qui a répondu.",
    # 21 Node-RED
    "Node-RED sert aux exploitants du réseau. Chaque heure, ce flux demande la prévision, "
    "compare le pic à la moyenne de la journée, et déclenche une alerte si l'écart dépasse le seuil. "
    "À gauche, le flux dans l'éditeur ; à droite, le tableau de bord avec l'alerte.",
    # 22 8 steps
    "Ces huit étapes ont toutes été exécutées et mesurées : le pipeline reproductible, "
    "les runs tracés, l'API en moins de cent millisecondes, la dérive détectée, "
    "le réentraînement, la mise à jour sans erreur, le retour arrière et l'alerte Node-RED.",
    # 23 Terminal proof
    "Et voici la preuve : la sortie réelle du terminal, qui relit les rapports produits "
    "par ces étapes. Le projet est aussi couvert par quarante-neuf tests Python et cinq tests Flutter, "
    "et les essais ont permis de trouver et corriger six vrais bugs.",
    # 24 Limits
    "Le projet a des limites : des données anciennes sans flux en temps réel, "
    "un seul ordinateur, et un effet de la chaleur supposé dans la simulation. "
    "Pour la suite : des intervalles de confiance, la surveillance de la météo en entrée, "
    "et des tableaux de bord. En production, il suffirait de remplacer le simulateur "
    "par les vrais compteurs.",
    # 25 Thanks
    "Pour conclure : de la donnée jusqu'à l'alerte, chaque étape est automatisée, tracée et mesurée. "
    "Merci de votre attention, je suis prêt à répondre à vos questions.",
]


def main(path):
    prs = Presentation(path)
    slides = list(prs.slides)
    if len(slides) != len(SCRIPTS):
        sys.exit(f"{len(slides)} slides but {len(SCRIPTS)} scripts")
    for slide, text in zip(slides, SCRIPTS):
        slide.notes_slide.notes_text_frame.text = text
    prs.save(path)
    print(f"{len(slides)} slides: notes written to {path}")


if __name__ == "__main__":
    main(sys.argv[1])
