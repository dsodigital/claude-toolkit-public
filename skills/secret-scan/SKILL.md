---
name: secret-scan
description: >
 Garde anti-fuite à lancer AVANT que quoi que ce soit sorte d'un périmètre (marque, client, projet):
 push vers un repo public ou partagé, partage externe d'un fichier, publication d'un artifact ou d'un
 livrable. Scanne un fichier/dossier (ou ce que git committerait) pour deux choses: les SECRETS (clés,
 tokens, App Passwords, mots de passe) et des MARQUEURS de périmètre définis par toi (nom de marque,
 produits, adresse, téléphones, e-mail de contact, noms d'équipe) dans un fichier local. Un seul match
 HARD bloque. Déclencher sur: avant de pousser, vérifie qu'il n'y a pas de fuite, scan avant push,
 y a-t-il un secret là-dedans, contrôle de confidentialité, avant de partager ce dossier.
---

# secret-scan, le garde avant la sortie d'un périmètre

> **Stack** · **Indispensable** : Node.js · voir `STACK.md`.

But: rendre impossible qu'un secret ou une trace confidentielle parte là où il ne doit pas. Une règle de confidentialité (rien de confidentiel dans un artefact public, aucune clé nulle part) est une INTENTION tant qu'aucun contrôle ne l'attrape; ce skill est le contrôle exécutable (convention « une règle sans contrôle est une intention »). Il attrape par exemple un App Password ou une clé d'API collés par erreur dans un fichier versionné.

## Quand le lancer (obligatoire)

- **Avant tout `git push`** sur un repo public ou partagé qui doit rester propre (pas de secret, pas de marqueur confidentiel).
- **Avant de partager un fichier/dossier** hors du périmètre (client, prestataire, public).
- **Avant de publier un artifact / livrable** destiné à sortir.
- En doute: le lancer coûte une seconde, une fuite coûte la confidentialité.

## Ce qu'il attrape

1. **Secrets (toujours, tier HARD)**: clés privées PEM, clés Anthropic/OpenAI/Google/AWS, tokens Slack/GitHub, JWT, **App Passwords** (6 blocs de 4 avec au moins un chiffre), et toute affectation `clé=valeur` sensible (`...password`, `...secret`, `...token`, `...api_key`, `...access_key`…).
2. **Marqueurs HARD (fuite certaine)**: les motifs que TU définis pour ton périmètre (nom de marque, produits, adresse, e-mail de contact, noms complets d'équipe) dans `markers.local.json`.
3. **Marqueurs REVIEW (à trancher)**: motifs ambigus (un mot qui peut être un faux positif, un prénom isolé). Listés pour que tu tranches, pas forcément une fuite.

## Comment le lancer

```bash
node <chemin-du-skill>/assets/scan.mjs [chemin]
```

- **`chemin`** = un fichier ou un dossier (scan récursif, ignore `.git`, `node_modules`, `dist`, `build`, `out`, `scratchpad`…).
- **Sans argument**: depuis un dépôt git, scanne exactement ce que git committerait (suivi + non-suivi non-ignoré). C'est le mode « avant push ».

Sortie: code `0` = rien ne bloque; code `1` = au moins un match → **ne pas laisser sortir tant qu'il reste un HARD**. Chaque match: `tier · fichier:ligne · nature · extrait masqué`. Le script est zéro-dépendance, s'exclut lui-même (et exclut sa liste de marqueurs), ne lit jamais un binaire, et **masque les valeurs de secret** (il ne recopie jamais un secret en clair).

## Définir tes marqueurs (moteur générique / marqueurs locaux)

Le script `scan.mjs` est **neutre**: il ne contient AUCUNE valeur de marque. Les marqueurs vivent dans **`assets/markers.local.json`** (à côté du script, **git-ignoré**), au format:

```json
{
 "hard": [{ "name": "Nom de marque", "re": "ma[\\s-]?marque", "flags": "i" }],
 "review": [{ "name": "Prénom ambigu", "re": "\\bAlex\\b" }]
}
```

Un modèle est fourni: **`assets/markers.example.json`**, copie-le en `markers.local.json` et mets tes vrais motifs (nom, produits, téléphones, e-mail, adresse, noms d'équipe). **`markers.local.json` ne sort JAMAIS du périmètre** (il porte les vraies valeurs). Pour un autre périmètre (client), duplique le skill et remplace `markers.local.json`: la MÉTHODE est constante, seuls les marqueurs changent. Si `markers.local.json` est absent, le scan tourne en **secrets seuls** et le signale. Ne jamais mettre de vraie valeur secrète où que ce soit: le fichier de marqueurs ne contient que des MOTIFS (regex), pas de secret.

### Qui le garde protège, et qui il ne protège pas

**Il protège l'organisation dont tu manipules les données, pas ton identité à toi.**

| Mettre en `hard` | Laisser passer |
|---|---|
| Employeur ou client, produits, taxonomie interne | Ton nom, sous toutes ses graphies (avec espace, avec tiret, collé) |
| Adresses postales, ville du siège, téléphones | Tes profils publics (LinkedIn, plateformes freelance) |
| `contact@` **et tout e-mail du domaine** de l'organisation | Ta structure personnelle, ton e-mail perso |
| Collègues en nom complet, clients et prospects | |

Mettre ton propre nom en `hard` produit du bruit à chaque push sans rien protéger, et pousse au contournement par `--no-verify`, ce qui désarme le garde pour de bon.

Deux pièges vérifiés sur le terrain:

- **Couvrir tout le domaine e-mail, pas seulement `contact@`.** Une règle limitée à l'adresse de contact laisse passer une adresse pro nominative (`prenom.nom@employeur.com`), qui identifie l'organisation aussi sûrement.
- **`scan.mjs` ne lit QUE les clés `hard` et `review`.** Toute autre clé, une liste `allow` par exemple, est **ignorée en silence** et donne l'illusion d'une règle active. Pour cesser de surveiller un motif, retire-le des listes et documente-le dans une clé `_non_surveille`, sinon quelqu'un le remettra.

Quand un push est bloqué, **lis la sortie complète avant de conclure**: un `[REVIEW]` n'est jamais bloquant, seul un `[HARD]` l'est. Diagnostiquer sur une sortie tronquée conduit à corriger la mauvaise chose.

## Branché en hook pre-push (automatique)

Sur un repo qui doit rester propre, `secret-scan` peut tourner **automatiquement avant chaque `git push`** via un hook local `.git/hooks/pre-push` (non versionné, propre à la machine). Il appelle `scan.mjs --exit-hard`: **bloque le push si un HARD (secret ou marqueur) est présent**, affiche les REVIEW sans bloquer. Bypass d'urgence: `git push --no-verify` (à éviter).

Pour l'ajouter à un repo (depuis sa racine, adapter le chemin du script à ta machine):

```bash
cat >.git/hooks/pre-push <<'EOF'
#!/bin/sh
SCAN="$HOME/.claude/skills/secret-scan/assets/scan.mjs"
[ -f "$SCAN" ] || { echo "pre-push: scan.mjs introuvable, garde non actif" >&2; exit 0; }
node "$SCAN" --exit-hard || { echo "PUSH BLOQUE par secret-scan (voir ci-dessus). Bypass: git push --no-verify" >&2; exit 1; }
EOF
chmod +x.git/hooks/pre-push
```

Le hook est **local** (jamais committé): il pointe un chemin de ta machine, inutile aux autres cloneurs. Il ne remplace pas un scan manuel avant un partage hors git.

## Si un secret est trouvé

Un secret exposé est **mort**: le révoquer et le régénérer chez le fournisseur (le retirer du dernier commit ne suffit pas, l'historique git le garde). Le déplacer ensuite en env non versionné. Cf. [[registre-erreurs]] (section sécurité).

## Garde-fous

- **Lecture seule**: le skill lit, il ne modifie ni ne pousse rien. Il rend un verdict, l'action (retirer, révoquer) reste humaine.
- **Il ne remplace pas le `.gitignore`**: le `.gitignore` empêche de committer, ce scan attrape ce qui passe malgré tout (un marqueur dans un fichier légitimement versionné, un secret collé par erreur).
- Ne jamais recopier un secret trouvé dans le chat ni dans un fichier: le script **masque toute valeur de secret par longueur** (jamais en clair). Garder cette discipline côté humain.
- **`markers.local.json` ne sort jamais du périmètre**: il contient les vraies valeurs. Le `scan.mjs`, lui, est générique et peut circuler. Ne jamais pousser `markers.local.json` vers un repo/partage.

## Chaînage

Amont: toute production destinée à sortir (livrable, artifact, contribution à un repo public/partagé). Aval: si HARD > 0 → correction (retrait du marqueur / rotation du secret) puis re-scan jusqu'à `0`. Voir [[registre-erreurs]], [[audit-avant-install]].