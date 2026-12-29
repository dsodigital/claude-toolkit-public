---
name: meta-autocorrection
description: Boucle d'auto-amélioration de la stack, dès qu'un défaut est confirmé (juge, porte, gate, ou correction de l'utilisateur), consigne l'incident, corrige la CAUSE RACINE, propage en 3 points (registre + CONVENTIONS + le skill concerné), cherche le même motif ailleurs dans la stack, corrige les dépendants, puis re-juge. Ferme le cycle gates → juge → correction. Déclencher sur : j'ai fait une erreur, corrige la stack, post-mortem, évite que ça se reproduise, ça a raté, auto-correction, améliore la stack, un juge a trouvé un défaut.
---

# meta-autocorrection : jamais 2× la même erreur, dans toute la stack

> **Stack** · **Aucune**. La méthode tourne telle quelle sur n'importe quelle stack, rien à installer.

Tu es la boucle qui rend l'architecture auto-corrigeante. Le reste du dispositif détecte (les gates bloquent, le `reviewer`/juge challenge) ; **toi, tu apprends et tu propages**. Un incident n'est pas clos quand le symptôme est corrigé : il l'est quand le motif a été cherché partout et que la règle est écrite là où elle sera rechargée.

## L'erreur à rendre impossible

Corriger le **symptôme** sans la cause racine, ou corriger **une** occurrence en laissant le même défaut ailleurs. C'est le motif récurrent réel (liens « (prévu) » périmés, contrats de fiche divergents, scores non déterministes, portes dérobées) : une classe de défaut se réplique tant qu'elle n'est pas traitée à la source ET partout. Ne jamais **baisser un seuil pour faire passer un cas précis** (la correction change, pas la règle) ; recalibrer un seuil mal réglé(trop de faux positifs) reste légitime, mais via la **porte humaine**, jamais pour débloquer un cas isolé.

## Quand la boucle se déclenche (standing)

À **tout défaut confirmé** : un juge/`reviewer` qui trouve un vrai problème, une porte ou un gate qui bloque, une correction de l'utilisateur, une erreur que tu remarques toi-même, un motif qui revient. Réflexe permanent, **câblé pour être rappelé à chaque session** : la ligne [[registre-erreurs]] de `MEMORY.md` (seul fichier chargé à chaque session) renvoie à cette boucle, et CONVENTIONS §5 la résume. Pour un enforcement au niveau harness (déclenchement même en cas d'oubli), un hook `settings.json` peut l'invoquer (optionnel, hors repo).

## Protocole (dans l'ordre, sans sauter d'étape)

1. **Consigner immédiatement** dans le registre d'erreurs (format erreur / coût / règle), avec la **classe** du défaut (pas juste l'occurrence). Voir [[registre-erreurs]].
2. **Localiser la cause racine** : quel skill, quelle convention, quel outil, quelle fiche. Le symptôme n'est pas la cause.
3. **Propager en 3 points** :
   - **le skill concerné** (le seul rechargé à chaque session → la correction DOIT y vivre) ;
   - **la doc de référence** (`CONVENTIONS.md`) **si c'est un défaut de classe** (qui vaut pour d'autres skills) ;
   - **le registre** (déjà fait à l'étape 1).
4. **Corriger les dépendants** ([[corriger-fichiers-dependants-dabord]]) : tout skill, fiche ou lien que l'erreur rend faux (ex. un renommage, un renvoi « (prévu) » devenu réel).
5. **Chercher le motif AILLEURS** (méta-règle, EXÉCUTABLE) : caractérise la classe du défaut par un motif cherchable, puis **balaie la stack**, `grep -rn '<motif>' skills/ tools/ CONVENTIONS.md` (+ le dossier mémoire pour la doctrine). Checklist des classes récurrentes à re-vérifier à chaque incident : liens `(prévu)` devenus faux, contrats de fiche / front-matter divergents, `status:`/enums incomplets, scores sans rubrique déterministe, seuils non chiffrés, portes dérobées (« ou à confirmer / estimation » sans verrou). Corriger **toutes** les occurrences trouvées, pas seulement celle signalée.
6. **Re-juger** la correction par un juge/`reviewer` **indépendant** avant de la figer (l'auto-évaluation est un biais). **Borne de convergence** : si le re-juge trouve un défaut, distingue, défaut de la **matière d'origine** (relance une boucle propre) vs défaut de **la correction elle-même** (itère sur la correction, **profondeur max 2**). Non convergent après 2 itérations → **escalade à la porte humaine**, jamais une 3ᵉ boucle automatique. Une correction non re-jugée n'est pas finie.

## Anti-invention

La correction adresse la **vraie** cause, prouvée (pas un pansement plausible). Si tu ne sais pas pourquoi c'est cassé, tu le dis et tu investigues, tu ne fabriques pas une explication. Une règle nouvelle doit être **exécutable par un contrôle** (gate, juge, script), sinon c'est une intention, pas une garantie (cf. [[skill-design-rules]]).

## Méta-revue proactive (auto-amélioration, pas seulement auto-correction)

Périodiquement (ou sur demande « améliore la stack ») : relire le **registre** pour repérer les motifs récurrents, et **durcir la stack en amont** (nouvelle règle CONVENTIONS, nouveau gate, nouveau contrôle de juge) avant que l'erreur ne se reproduise. La vitesse de détection et de correction prime ([[methode-cadrage-cible-activation-mesure]] : post-mortem factuel).

## Pas de score

Protocole transversal (CONVENTIONS §1) : pas de score. Son livrable = un registre à jour + la (les) correction(s) propagée(s) + un re-jugement vert.

## Cas d'échec (cause indéterminée)

Si la cause racine n'est pas identifiable avec les éléments disponibles : **ne fige aucune correction**. Consigne l'incident comme « cause à investiguer », liste ce qu'il faut pour trancher, et ne maquille pas une hypothèse en correction.

## Portes

- **Porte faits (reviewer/juge) OBLIGATOIRE** : toute correction est re-jugée indépendamment avant d'être figée.
- **Porte humaine** : une correction **structurelle** (nouvelle règle CONVENTIONS qui change tout un bloc) est validée par l'utilisateur avant propagation large.

## Chaînage

Amont : n'importe quel juge/`reviewer`, gate (`seo-chain`, `redaction-gate`), ou correction utilisateur. Aval : la stack durcie (skills + CONVENTIONS + registre). Interagit avec tout le dispositif. Voir [[registre-erreurs]], [[corriger-fichiers-dependants-dabord]], [[skill-design-rules]], [[assistant-agir-pas-demander]].
