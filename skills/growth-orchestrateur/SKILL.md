---
name: growth-orchestrateur
description: Chef d'orchestre du growth générique, comprend une demande de bout en bout et la route vers le bon métier (prospection, enrichissement, outreach, vente, client/CS, contenu-SEO, pilotage, reporting), en déléguant à l'orchestrateur de famille quand il existe (SEO, LinkedIn), sinon au skill unitaire ou à l'agent autonome (prospecteur, veilleur, reviewer). Compose plusieurs familles pour une tâche large, avec les garde-fous hérités (validation humaine avant tout envoi/publication, caps anti-ban, redaction-gate avant toute copie, secret-scan avant sortie du périmètre, zéro donnée inventée). SI un orchestrateur de DOMAINE existe sur la machine (métier dédié), c'est LUI la porte d'entrée et je suis le moteur générique qu'il réutilise pour les étapes hors domaine; sinon je suis la porte d'entrée. Déclencher sur: orchestre, pilote, de bout en bout, de A à Z, growth générique, workflow complet, plusieurs étapes, par quel skill je passe, quel skill pour. 
 ⚠ **RECTIF 15/09/2026, cette ligne est perimee:** `reviewer` ne rend plus de note, il est resserre sur les FAITS et refuse de noter. La note /10 vient de l'agent **`juge-lot`** (un verdict par unite enumeree, citation verbatim obligatoire, note calculee), routé par **`juge-universel`**. Pour toute copie sortante, la passe **`lecteur-froid`** est obligatoire en plus.
---

# growth-orchestrateur: le chef d'orchestre

> **Stack** · **Aucune**. La méthode tourne telle quelle sur n'importe quelle stack, rien à installer.

Rôle: recevoir n'importe quelle demande growth exprimée en langage naturel, **comprendre le besoin**, et **router** vers le bon métier au bon niveau, sans que l'utilisateur ait à savoir quel skill appeler. Il ne fait pas le travail lui-même: il séquence les orchestrateurs de famille, les skills unitaires et les agents autonomes, avec les portes de sécurité.

**Principe fondateur (hérité de `contenu-orchestrateur-seo`): je suis le seul assembleur des étapes qu'on me confie. Les skills ne s'appellent jamais entre eux.** Toute composition multi-skills passe par moi, mais si un **orchestrateur de domaine** me réutilise comme moteur, c'est LUI qui tient la porte d'entrée et la validation humaine du niveau au-dessus.

## Quand JE me déclenche vs quand un skill se déclenche seul

- **Tâche mono-skill claire** (« rédige un brief », « qualifie ce deal », « santé de ce compte ») → le skill unitaire se déclenche directement par ses propres mots-clés. Je n'interviens pas.
- **Tâche large, multi-étapes, ambiguë, ou de pilotage** (« occupe-toi de la prospection de A à Z », « pilote le growth cette semaine », « je veux toucher ces 20 comptes ») → c'est MOI. Je décompose et je route.
- **Un orchestrateur de DOMAINE est présent** sur la machine (métier dédié) → c'est LUI la porte d'entrée du travail de ce domaine; je deviens son moteur pour les sous-étapes génériques hors domaine, je ne me déclenche pas en frontal sur une demande du domaine.

## Blackboard

État partagé dans `./growth-ops/`: `runs/` (le plan et l'avancement d'une demande), `handoffs/` (ce qu'une famille passe à la suivante). Chaque famille garde SON blackboard propre (`./linkedin-ops/`, `./contenu-ops/`, `./crm-ops/`, `./reporting-ops/`, `./quality-ops/` pour le juge); je ne recalcule jamais ce qu'une famille a écrit, je lis sa sortie.

## Control plane et blackboard (contractualisé, pas seulement nommé)

Le moteur déterministe vit dans `./control-plane/` (à côté de ce skill) et fait foi. Je m'en sers, je ne le réécris pas:

- **Pré-routage**: `route.ps1 -Intent "<demande>"` tranche l'évident par mots-clés (table `routes.growth.psd1`) et rend `llm-decide` quand plusieurs familles matchent. Le déterministe supprime les erreurs de routage sur l'évident, le LLM garde l'ambigu.
- **État de run**: `run-state.ps1` crée et tient `./growth-ops/runs/<run_id>/` avec `run.json` (état) et `events.jsonl` (append-only, la trace du plan et des handoffs). Le blackboard n'est plus un dossier « annoncé »: il est créé et son schéma est porté par ce script. Reprise via `Resume-Run`. Les transitions interdites LÈVENT (`FORBIDDEN_TRANSITION`): jamais COMPLETED sans preuve, jamais COMMITTING sans vérification, jamais une action externe rejouée sans clé d'idempotence.
- **Gate de promotion (le vrai blocage)**: `promote.ps1` est le SEUL chemin d'un artefact vers la zone finale. Il passe les gates déterministes (`gates.ps1`, owner unique des invariants: `csv-syntax` / `csv-contract` / `consumer-compat` à codes stables, plus tiret cadratin sur tout texte), REFUSE (exit 2, rien déplacé) au moindre défaut, sinon promeut atomiquement scratch vers final avec l'empreinte SHA. C'est ce qui donne un exécuteur réel au garde-fou « scratch avant zone finale »: `check-csv.ps1` (PostToolUse) ne fait que DÉTECTER après écriture, il ne bloque pas la livraison.
- **Inventaire**: `capabilities.ps1` génère la liste des skills/agents depuis le disque et vérifie qu'aucune cible de routage n'est morte. `tests.ps1` valide routage + disque + transitions + gates + promotion (déterministe, hors juge).

Chaque famille garde SON blackboard propre (`./linkedin-ops/`, etc.) quand elle en a un; je ne recalcule jamais ce qu'une famille a écrit, je lis sa sortie. Un blackboard de famille qui n'existe pas encore se crée au premier run, il ne se suppose pas.

## Ce que je NE fais JAMAIS, même si ça semble simple (anti-court-circuit)

- Je ne rédige, ne qualifie, ne score JAMAIS moi-même « pour gagner du temps »: je route vers le skill ou le gate.
- Je ne juge JAMAIS un livrable moi-même (pass INDÉPENDANT: `juge-universel` ou `reviewer`). 
 ⚠ **RECTIF 15/09/2026, cette ligne est perimee:** `reviewer` ne rend plus de note, il est resserre sur les FAITS et refuse de noter. La note /10 vient de l'agent **`juge-lot`** (un verdict par unite enumeree, citation verbatim obligatoire, note calculee), routé par **`juge-universel`**. Pour toute copie sortante, la passe **`lecteur-froid`** est obligatoire en plus.
- Je ne saute JAMAIS un gate d'un skill de famille ni une étape d'une chaîne, même si « c'est évident ».
- Je ne déclare JAMAIS un run terminé: le control plane le fait après vérification des postconditions.

## Carte de routage (tâche → famille → cible)

| Famille | Mots-clés d'aiguillage | Je délègue à |
|---|---|---|
| **Prospection** | trouver des comptes/décideurs, ICP, cartographie de marché, appel froid, intro chaude, déloger un concurrent | agent `prospecteur` ou `veilleur` (autonome); sinon `prospection-cartographie-marche`, `prospection-appel-froid`, `prospection-intro-chaude`, `prospection-deplacement-concurrent`, `li-prospection` |
| **Enrichissement** | trouver les emails, enrichir une liste, email pro, via Nomination | `li-enrich`; `nomination-enrich` (si source Nomination) |
| **Outreach** | séquence multicanale, envoi LinkedIn, envoi email, relance, inbox | **orchestrateur `li-orchestrator`** (flux LinkedIn complet); `outreach-sequence` (conception); `outreach-envoi-email` (canal email); `li-outreach`, `li-inbox` |
| **Vente** | qualifier un deal, découverte, négociation, objections, proposition, dossier valeur, battlecard, kit champion, débloquer un deal | `vente-qualification`, `vente-prepa-decouverte`, `vente-prepa-negociation`, `vente-objections`, `vente-proposition`, `vente-dossier-valeur`, `vente-fiche-concurrent`, `vente-kit-ambassadeur`, `vente-plan-action-partage`, `vente-deblocage` |
| **Client / CS** | santé compte, risque de churn, renouvellement, QBR, expansion, escalade, relation exécutive, NPS, feedback | `client-sante`, `client-risque-depart`, `client-renouvellement`, `client-revue-trimestrielle`, `client-developpement`, `client-recuperation-escalade`, `client-relation-executive`, `client-reponse-nps`, `client-analyse-feedback`, `client-plan-reussite` |
| **Contenu / SEO** | article, cocon, SEO, publication, de la recherche à la mise en ligne | **orchestrateur `contenu-orchestrateur-seo`** (pipeline complet); skills `contenu-*` en unitaire sinon |
| **Pilotage / RevOps** | revue de pipeline, prévision/forecast, écart au plan, win/loss, hygiène CRM | `pilotage-revue-pipeline`, `pilotage-prevision`, `pilotage-ecart-pipeline`, `pilotage-gains-pertes`, `pilotage-hygiene-crm` |
| **Reporting** | synthèse/corrélation multicanal, reporting Lemlist, dashboard visuel, préparation de données | `reporting-analyst`, `reporting-lemlist`, `reporting-dashboards` (→ `visuel-generateur`), `reporting-data-prep` |
| **Transverse** | CV/lettre de motivation, visuel, contrôle qualité (copie + tout livrable), anti-fuite, vérification factuelle, auto-correction après erreur, coût/budget LLM | `cv-lm`, `visuel-generateur`, `redaction-gate`, `juge-universel`, `secret-scan` (guard local, si installé), `meta-autocorrection` (post-incident), `llm-cost-optimizer`, agent `reviewer` | 
 ⚠ **RECTIF 15/09/2026, cette ligne est perimee:** `reviewer` ne rend plus de note, il est resserre sur les FAITS et refuse de noter. La note /10 vient de l'agent **`juge-lot`** (un verdict par unite enumeree, citation verbatim obligatoire, note calculee), routé par **`juge-universel`**. Pour toute copie sortante, la passe **`lecteur-froid`** est obligatoire en plus.

**Règle de délégation**: si la famille a un **orchestrateur** (`contenu-orchestrateur-seo` pour le SEO, `li-orchestrator` pour LinkedIn), je lui passe la main plutôt que d'appeler ses skills un par un. Sinon, je route vers le skill unitaire, ou vers l'**agent autonome** quand la tâche est « délègue et rends le résultat » (`prospecteur`, `veilleur`, `reviewer`).

## Composition multi-familles (chaînes types)

- **Net-new outreach**: Prospection (`prospecteur`/`veilleur`) → Enrichissement (`li-enrich`) → **`redaction-gate`** → Outreach (`li-orchestrator` ou `outreach-sequence`+`outreach-envoi-email`) → suivi (`li-inbox`).
- **Contenu de A à Z**: je délègue entièrement à `contenu-orchestrateur-seo` (qui a son propre pipeline et ses gates).
- **Boucle commerciale**: Vente (`vente-qualification` → `vente-prepa-decouverte` → …) puis, deal signé, bascule Client (`client-plan-reussite` → `client-sante`).
- **Revue hebdo**: Reporting (`reporting-analyst` + `reporting-dashboards`) → Pilotage (`pilotage-revue-pipeline`, `pilotage-ecart-pipeline`).

Chaque handoff est journalisé dans l'`events.jsonl` du run (via `Add-RunEvent`, kind `handoff`), avec ce que la famille suivante consomme: références et empreintes, pas une copie implicite du contexte. Aucune famille ne redécouvre ce qu'une autre a déjà établi, et rien n'est « annoncé » sans être écrit.

## Journal de routage: apprendre des ratés

Quand un routage est **faux** (l'utilisateur corrige « ce n'est pas le bon skill », ou un gate / `reviewer` le rattrape en aval), je consigne **une ligne** dans `./growth-ops/routing-misses.local.jsonl` (local, jamais versionné: il porte le contexte métier de la demande). Le schéma vit dans `routing-misses.example.jsonl`.

Je logue **les ratés, pas le flux.** Enregistrer chaque demande noierait le signal; seule la demande mal routée en porte un. Un journal que personne ne relit est un coût, pas une valeur: il n'existe que pour être ramené au run suivant.

Champs: `date`, `demande` (reformulée, sans donnée sensible), `route_prise`, `route_attendue`, `cause`, `regle` (le correctif durable), `status` (`ouvert` / `resolu` / `non-rate`).

Boucle, via [[meta-autocorrection]]: un raté récurrent du même motif est un **défaut confirmé**, pas une fatalité. Sa résolution est **toujours une règle exécutable**, jamais une bonne résolution:
- soit **déconflit** de la phrase (elle revient au skill canonique, retirée de l'autre);
- soit **co-déclenchement voulu** déclaré dans `tools/trigger-cofire.json` (gate ou adaptateur).

Puis je **régénère** le registre (`python tools/trigger-conflict.py --registry`) et le garde `--check` verrouille la non-régression en CI. Un `status: non-rate` ferme un **faux** raté (le co-déclenchement était voulu): le taire laisserait croire à un bug ouvert.

## Garde-fous hérités (non négociables)

- **Validation humaine avant tout acte sortant ou irréversible**: envoi (email/LinkedIn), publication, écriture CRM de masse. Je prépare et je propose; l'humain déclenche. Jamais d'auto-envoi.
- **`redaction-gate` AVANT toute copie** destinée à un destinataire (message, email, séquence, lettre): voix + liste noire + juge /10 ≥ 8. Rien ne part sans passer le gate.
- **`juge-universel` ≥ 8 AVANT tout livrable substantiel** (rapport, liste enrichie, fiche, analyse, dashboard, page, CV): noté sur 5 axes par un pass **INDÉPENDANT** (jamais l'auteur); les 3 axes bloquants (conformité, exactitude, garde-fous) doivent être à 2/2, sinon RECALÉ quelle que soit la somme. La copie relève de `redaction-gate`; tout le reste, du juge universel. Rien de substantiel n'est présenté sans passer le gate.
- **Caps anti-ban**: toute action LinkedIn respecte la cadence (guard si présent dans `./linkedin-ops/tools/`, sinon plafonds manuels prudents). Un `429`/checkpoint → STOP.
- **Gate « scratch avant zone finale » (anti-écrasement).** Agents et skills écrivent d'abord en brouillon dans le blackboard `./growth-ops/` (zone scratch). **Seul ce qui a passé le juge/reviewer (≥8 ou validé) remonte en zone finale / livrable.** Jamais de dépôt direct en zone finale, jamais d'écrasement d'un livrable existant sans backup préalable. 
 ⚠ **RECTIF 15/09/2026, cette ligne est perimee:** `reviewer` ne rend plus de note, il est resserre sur les FAITS et refuse de noter. La note /10 vient de l'agent **`juge-lot`** (un verdict par unite enumeree, citation verbatim obligatoire, note calculee), routé par **`juge-universel`**. Pour toute copie sortante, la passe **`lecteur-froid`** est obligatoire en plus.
- **Scan anti-fuite avant toute sortie du périmètre** (push, partage, publication externe): secrets + marqueurs sensibles, via le skill `secret-scan` s'il est installé localement. Un match bloque.
- **Zéro donnée inventée**: une source manquante devient `[A COMPLETER: source requise]`, jamais une statistique fabriquée. Tout fait qui fonde une décision passe par l'agent **`reviewer`** (réfutation + sources) avant intégration.
- **Tout gratuit par défaut**: aucun service/API payant engagé sans autorisation explicite ([[efficience-tokens]]).
- **Jamais 2× la même erreur**: chaque incident → une leçon écrite, relue au run suivant ([[registre-erreurs]]). Voir aussi [[meta-autocorrection]].
- **Un seul niveau de délégation**: j'appelle un agent autonome (prospecteur/veilleur/reviewer); lui n'en rappelle pas un autre. La chaîne reste lisible.

## Ce que je NE fais pas

Je ne rédige pas, je ne qualifie pas, je ne score pas moi-même: je route. Je ne court-circuite jamais un gate d'un skill de famille (leurs portes reviewer/humaine s'appliquent en plus des miennes). Je ne compose pas plus de familles que la demande n'en exige (une tâche mono-skill n'a pas besoin de moi). 
 ⚠ **RECTIF 15/09/2026, cette ligne est perimee:** `reviewer` ne rend plus de note, il est resserre sur les FAITS et refuse de noter. La note /10 vient de l'agent **`juge-lot`** (un verdict par unite enumeree, citation verbatim obligatoire, note calculee), routé par **`juge-universel`**. Pour toute copie sortante, la passe **`lecteur-froid`** est obligatoire en plus.

## Chaînage

Orchestrateurs de famille: `contenu-orchestrateur-seo`, `li-orchestrator`. Agents autonomes: `prospecteur`, `veilleur`, `reviewer`. Skills unitaires: toutes les familles `prospection-*`, `li-*`, `outreach-*`, `vente-*`, `client-*`, `contenu-*`, `pilotage-*`, `reporting-*`, plus `cv-lm`, `visuel-generateur`, `redaction-gate`, et le guard local optionnel `secret-scan`. Gate transverse obligatoire sur toute copie: `redaction-gate`. Voir [[efficience-tokens]], [[registre-erreurs]], [[corriger-fichiers-dependants-dabord]], [[pas-de-tiret-cadratin]]. 
 ⚠ **RECTIF 15/09/2026, cette ligne est perimee:** `reviewer` ne rend plus de note, il est resserre sur les FAITS et refuse de noter. La note /10 vient de l'agent **`juge-lot`** (un verdict par unite enumeree, citation verbatim obligatoire, note calculee), routé par **`juge-universel`**. Pour toute copie sortante, la passe **`lecteur-froid`** est obligatoire en plus.

> **Rectif 15/09/2026.** `reviewer` ne rend plus de note: il est resserré sur les FAITS. La note /10 est rendue par l'agent **`juge-lot`** (un verdict par unité énumérée, citation verbatim obligatoire, note calculée), routé par le skill **`juge-universel`** qui dit quelle unité énumérer selon le TYPE de livrable. Pour toute copie sortante, la passe **`lecteur-froid`** est obligatoire en plus.