# -*- coding: utf-8 -*-
"""Detecte les collisions de declencheurs entre skills, et genere le registre.

Un declencheur vit DANS la description du SKILL.md : c'est la source de verite,
lue au moment ou Claude Code decide quel skill charger. Ce script ne l'invente
pas, il l'EXTRAIT. Le registre CSV en derive (option --registry), il ne se
saisit jamais a la main : un CSV tenu en parallele des frontmatters divergerait
au premier skill ajoute, exactement le defaut 76 vs 82 du hub.

    python tools/trigger-conflict.py              liste les collisions + verdict
    python tools/trigger-conflict.py --check      sort 1 si une collision PAIRE subsiste
    python tools/trigger-conflict.py --registry triggers.csv   ecrit le registre annote

POURQUOI UN VERDICT ET PAS UN SIMPLE "collision oui/non". Deux skills qui
partagent une phrase ne sont pas toujours un defaut. Le modele de la stack a
deux co-declenchements VOULUS :

  1. un GATE transverse (redaction-gate, juge-universel...) est fait pour se
     declencher EN PLUS du skill metier : rediger un cold email doit charger
     cold-email ET redaction-gate. Les separer affaiblirait le gate.
  2. une COUCHE adaptateur/orchestrateur (seo-orchestrator, wp-contenu-adapter,
     growth-orchestrateur...) se charge AVANT le skill unitaire pour lui brancher
     les bons outils : "cocon semantique" route legitimement vers seo-orchestrator
     (couche) ET contenu-cocon-semantique (unite).

Ces skills-la sont declares LAYERS. La regle : une collision est TOLEREE tant
qu'au plus UN de ses membres n'est PAS une couche. Autrement dit, un gate ou un
adaptateur qui co-declenche avec UN seul skill unitaire est normal ; deux skills
unitaires PAIRS qui se disputent la meme phrase (sans relation de chargement)
est le vrai defaut, celui qu'on veut casser en CI.

  {cold-email, redaction-gate}            -> 1 non-couche -> TOLERE
  {contenu-cocon-semantique, seo-orchestrator} -> 1 non-couche -> TOLERE
  {cold-email, outreach-sequence}         -> 2 non-couches  -> COLLISION (echec)

Un fichier tools/trigger-cofire.json optionnel peut ajouter des LAYERS ou des
groupes explicitement toleres, sans toucher au code. Un slug inconnu dedans sort
en erreur (code 2), jamais en silence : une allowlist qui vise un skill supprime
donnerait une fausse assurance.
"""
import argparse
import csv
import glob
import io
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.dirname(os.path.abspath(__file__))
SKILLS_DIR = os.path.join(os.path.dirname(ROOT), "skills")
COFIRE_FILE = os.path.join(ROOT, "trigger-cofire.json")
# Registre genere, commite comme carte de l'orchestrateur. Source de verite =
# les frontmatters ; ce fichier en DERIVE. --check le regenere et refuse la
# derive, comme gen-stack.py garde STACK.md.
REGISTRY = os.path.join(SKILLS_DIR, "TRIGGERS.csv")

# Couches transverses : gate + orchestrateurs/adaptateurs faits pour co-charger.
# Une collision qui n'implique qu'UNE seule non-couche est un co-declenchement
# voulu, pas un defaut. Tenu ici, surchargeable par trigger-cofire.json.
LAYERS_DEFAUT = {
    # gates transverses
    "redaction-gate", "juge-universel", "secret-scan", "meta-autocorrection",
    # orchestrateurs / adaptateurs (charges AVANT le skill unitaire)
    "growth-orchestrateur", "seo-orchestrator", "contenu-orchestrateur-seo",
    "wp-contenu-adapter", "li-orchestrator", "hs-recall",
}

# marqueur de debut de zone declencheurs, tolerant aux accents
TRIG_MARK = re.compile(
    r"(?:a\s+)?d[eé]clench\w*\s+(?:sur|pour|quand|d[eè]s|a|à)"
    r"|se\s+d[eé]clenche\s+sur"
    r"|quand\s+l['’]utilisateur\s+dit",
    re.I)
NEG_MARK = re.compile(r"\bpas\s+pour\b", re.I)


def sans_accent(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower())
                   if unicodedata.category(c) != "Mn")


def norm(s):
    s = sans_accent(s)
    s = re.sub(r"[«»\"'“”]", " ", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return s.strip()


def slug_de(path):
    return os.path.basename(os.path.dirname(path))


def frontmatter(txt):
    m = re.match(r"^---\s*\n(.*?)\n---", txt, re.S)
    return m.group(1) if m else ""


def description(fm):
    dm = re.search(r"description:\s*>?\s*\n?(.*?)(?:\n[a-z_]+:\s|\Z)", fm, re.S)
    return dm.group(1) if dm else fm


def phrases_de(desc):
    """Declencheurs positifs : segments de la zone triggers + spans cites."""
    out = set()
    # a) spans entre guillemets, partout dans la description
    for q in re.findall(r"[«\"“]\s*(.+?)\s*[»\"”]", desc):
        p = norm(q)
        if 2 < len(p) < 60 and len(p.split()) <= 8:
            out.add(p)
    # b) segments virgule/point-virgule dans la zone qui suit le 1er marqueur
    mk = TRIG_MARK.search(desc)
    if mk:
        zone = desc[mk.end():].split("\n\n")[0]
        # coupe une eventuelle 2e phrase explicative apres un point isole
        for seg in re.split(r"[,;]| ou | et ", zone):
            seg = re.sub(r'^[\s:.\-«"“]+|[\s.:»"”]+$', "", seg)
            p = norm(seg)
            if 3 < len(p) < 45 and len(p.split()) <= 7:
                out.add(p)
    return out, bool(mk)


def negatifs_de(desc):
    """Anti-declencheurs explicites (\"PAS pour X\") : signal pour l'orchestrateur."""
    out = set()
    for m in NEG_MARK.finditer(desc):
        seg = desc[m.end():m.end() + 80].split(".")[0].split(",")[0]
        p = norm(seg)
        if 3 < len(p) < 45:
            out.add(p)
    return out


def charge_cofire():
    """LAYERS + groupes toleres, avec garde bruyant sur les slugs inconnus."""
    layers = set(LAYERS_DEFAUT)
    groupes = []
    if os.path.exists(COFIRE_FILE):
        data = json.load(open(COFIRE_FILE, encoding="utf-8"))
        layers |= set(data.get("layers", []))
        groupes = [set(g) for g in data.get("cofire", [])]
    return layers, groupes


def lire_skills():
    skills = {}
    for path in sorted(glob.glob(os.path.join(SKILLS_DIR, "*", "SKILL.md"))):
        slug = slug_de(path)
        desc = description(frontmatter(open(path, encoding="utf-8").read()))
        pos, has = phrases_de(desc)
        skills[slug] = {"phrases": pos, "neg": negatifs_de(desc), "has": has}
    return skills


def registre_texte(skills, layers):
    """Le registre annote, comme texte, pour ecrire ET comparer a l'octet pres."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["skill", "famille", "couche", "type", "phrase"])
    for slug in sorted(skills):
        fam = slug.split("-")[0]
        couche = "oui" if slug in layers else ""
        for ph in sorted(skills[slug]["phrases"]):
            w.writerow([slug, fam, couche, "declencheur", ph])
        for ph in sorted(skills[slug]["neg"]):
            w.writerow([slug, fam, couche, "anti-declencheur", ph])
    return buf.getvalue()


def collisions(skills):
    idx = {}
    for slug, d in skills.items():
        for ph in d["phrases"]:
            idx.setdefault(ph, set()).add(slug)
    return {ph: s for ph, s in idx.items() if len(s) > 1}


def toleree(membres, layers, groupes):
    if any(membres <= g for g in groupes):
        return True
    # au plus une non-couche => co-declenchement gate/adaptateur voulu
    return len(membres - layers) <= 1


def die(msg, code=2):
    print("ERREUR : " + msg, file=sys.stderr)
    raise SystemExit(code)


def main():
    ap = argparse.ArgumentParser(description="Detecteur de collision de declencheurs.")
    ap.add_argument("--check", action="store_true",
                    help="sort 1 si une collision PAIRE subsiste OU si le registre a derive")
    ap.add_argument("--registry", metavar="CSV", nargs="?", const=REGISTRY,
                    help="ecrit le registre annote (defaut : skills/TRIGGERS.csv)")
    args = ap.parse_args()

    skills = lire_skills()
    layers, groupes = charge_cofire()

    # garde : un slug d'allowlist qui ne designe aucun skill = fausse assurance
    inconnus = (layers | set().union(*groupes) if groupes else layers) - set(skills)
    inconnus -= LAYERS_DEFAUT  # le defaut peut precéder un skill; on ne verifie que l'overlay
    if inconnus:
        die("trigger-cofire.json vise des skills inexistants : "
            + ", ".join(sorted(inconnus)))

    texte = registre_texte(skills, layers)
    if args.registry:
        with open(args.registry, "w", newline="", encoding="utf-8") as f:
            f.write(texte)
        print("Registre ecrit : %s (%d skills)" % (args.registry, len(skills)))

    cols = collisions(skills)
    paires, tolerees = [], []
    for ph, membres in cols.items():
        (tolerees if toleree(membres, layers, groupes) else paires).append((ph, membres))

    sans_trig = sorted(s for s, d in skills.items() if not d["has"]
                       and not d["phrases"])
    if sans_trig:
        print("Skills sans aucun declencheur detecte : " + ", ".join(sans_trig))

    print("\nCollisions PAIRES (a corriger) : %d" % len(paires))
    for ph, m in sorted(paires):
        print("  [%s]  ->  %s" % (ph, ", ".join(sorted(m))))
    print("\nCo-declenchements toleres (gate/adaptateur) : %d" % len(tolerees))
    for ph, m in sorted(tolerees):
        print("  [%s]  ->  %s" % (ph, ", ".join(sorted(m))))

    if args.check:
        derive = (not os.path.exists(REGISTRY)
                  or open(REGISTRY, encoding="utf-8").read() != texte)
        echec = False
        if paires:
            print("\nECHEC : %d collision(s) paire(s). Deconflit la phrase (garde-la "
                  "au skill canonique) ou declare le co-declenchement dans "
                  "tools/trigger-cofire.json si il est voulu." % len(paires),
                  file=sys.stderr)
            echec = True
        if derive:
            print("\nECHEC : skills/TRIGGERS.csv a derive des frontmatters. "
                  "Relance : python tools/trigger-conflict.py --registry",
                  file=sys.stderr)
            echec = True
        if echec:
            raise SystemExit(1)
        print("\nOK : aucune collision paire, registre a jour.")


if __name__ == "__main__":
    main()
