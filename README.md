# claude-toolkit-public

Vitrine allégée de l'architecture IA utilisée chez **DSO Digital** avec Claude Code.
Ce dépôt expose la **méthode** et les **pièces structurantes** (routage, séparation auteur/relecteur, contrôles déterministes avant l'IA, boucle d'amélioration continue), sans aucune donnée client, sans secret et sans les prompts métiers privés.

> L'environnement complet de production comprend plus de 190 skills, une trentaine de connecteurs MCP et 11 agents spécialisés. Ce dépôt en montre l'ossature réutilisable.

---

## Pourquoi cette architecture existe

Quand on dépasse 10 à 15 skills dans Claude Code, trois problèmes apparaissent vite :

1. **Deux skills se disputent la même demande.** La description de chacun finit par se recouper et le modèle choisit parfois le mauvais.
2. **L'IA s'auto-évalue dans la même session.** Un agent qui relit son propre texte garde ses biais de départ et laisse passer des phrases floues ou des faits non vérifiés.
3. **Les mêmes erreurs reviennent.** Corriger un oubli dans le chat ne change rien pour la session suivante.

Les quatre règles retenues ici répondent à ces trois problèmes :

- **Un seul routeur, jamais de skills qui s'appellent en chaîne cachée.** `growth-orchestrateur` décompose les demandes complexes. `tools/trigger-conflict.py` vérifie qu'aucune phrase ne déclenche deux skills unitaires concurrents.
- **Un script déterministe passe toujours avant un juge IA.** Ce qu'une regex, un test ou un schéma peut bloquer (secrets, collisions de déclencheurs, format, liens) ne consomme ni tokens ni jugement probabiliste.
- **L'auteur ne note jamais son travail.** Les agents `reviewer` (réfutation factuelle) et `lecteur-froid` (lecture vierge sans outils) tournent en lecture seule dans un contexte séparé.
- **Une erreur répétée devient un contrôle.** Chaque incident est consigné dans un registre d'erreurs. Au bout de trois récidives, la règle devient un script bloquant.

---

## Contenu du dépôt

```text
claude-toolkit-public/
├── README.md
├── LICENSE
├── .gitignore
├── settings.local.json.example      # Modèle vide (aucun secret)
├── docs/
│   └── schema-architecture-dso.svg  # Schéma visuel complet (5 étages)
├── skills/
│   ├── growth-orchestrateur/        # Routeur principal (un seul niveau de délégation)
│   │   └── SKILL.md
│   ├── meta-autocorrection/         # Boucle d'apprentissage après erreur
│   │   └── SKILL.md
│   ├── secret-scan/                 # Garde-fou anti-fuite (secrets + marqueurs locaux)
│   │   └── SKILL.md
│   └── TRIGGERS.example.csv         # Extrait anonymisé de carte de déclencheurs
├── agents/
│   ├── reviewer.md                  # Vérification factuelle adversariale (lecture seule)
│   └── lecteur-froid.md             # Lecteur sans outils (tools: []) pour tester la clarté
├── tools/
│   └── trigger-conflict.py          # Détecte les collisions paires vs co-déclenchements voulus
└── templates/
    └── registre-erreurs.example.md  # Modèle de registre d'erreurs actionnable
```

---

## Démarrage rapide

### 1. Copier l'ossature dans un projet Claude Code

```bash
cp -r skills/ .claude/skills/
cp -r agents/ .claude/agents/
```

### 2. Tester la détection de collisions entre skills

```bash
python tools/trigger-conflict.py
python tools/trigger-conflict.py --check
```

Le script distingue deux cas :
- **Co-déclenchement voulu** (un gate transverse comme `secret-scan` ou un orchestrateur qui se charge en plus d'un skill métier) : toléré.
- **Collision paire** (deux skills unitaires qui se disputent la même phrase) : échec CI (`exit 1`).

### 3. Ajouter vos propres garde-fous

- Partez de `templates/registre-erreurs.example.md` pour noter chaque erreur réelle.
- Dès qu'une même classe d'erreur apparaît 3 fois, transformez la règle en script exécutable.
- Ne commitez jamais vos clés API ni vos listes de marqueurs internes (`settings.local.json`, `markers.local.json`).

---

## Lire le retour d'expérience complet

- Article technique (architecture, agents, skills et choix d'ingénierie) : [dsodigital.com/blog/stack-196-skills-ia/](https://www.dsodigital.com/blog/stack-196-skills-ia/)
- Guide dirigeant PME (sans code) : [dsodigital.com/blog/architecture-ia-methode/](https://www.dsodigital.com/blog/architecture-ia-methode/)

## Licence

MIT. Libre de réutilisation, adaptation et partage.
