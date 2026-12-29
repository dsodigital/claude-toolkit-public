# Registre des erreurs (modèle)

Chaque erreur confirmée (par un relecteur, un script ou un retour humain) se consigne ici avec sa **classe**, pas seulement son symptôme.
Règle : **à la 3e récidive d'une même classe, la règle devient un contrôle automatique (script ou hook).**

| Date | Classe | Ce qui s'est passé | Coût / impact | Règle exécutable ajoutée | Compteur récidive |
|---|---|---|---|---|---|
| 2026-01-10 | `FAIT-NON-SOURCE` | Chiffre repris d'un brouillon sans source primaire | Crédibilité | Exiger un identifiant de preuve vérifié avant publication | 1 / 3 |
| 2026-01-14 | `COLLISION-SKILL` | Deux skills se sont déclenchés sur la même demande | Mauvaise trame chargée | Exécuter `python tools/trigger-conflict.py --check` | 1 / 3 |
| 2026-01-20 | `COPIE-FLOUE` | Texte validé par l'auteur mais incompréhensible pour un lecteur neuf | Refus client | Rendre obligatoire la passe `lecteur-froid` (`tools: []`) | 1 / 3 |
