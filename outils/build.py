#!/usr/bin/env python3
"""Construit le portail Codexyon (une seule page HTML) et le fichier d'import BookStack
à partir des fiches markdown de ../fiches."""
import json, re, sys
from pathlib import Path
import markdown

RACINE = Path(__file__).resolve().parent.parent
FICHES = RACINE / "fiches"
SORTIE = RACINE / "build"

CATEGORIES = [
    ("linux",    "Linux",                     "#f2b84b", "Systèmes, services, disques, réseau et SSH"),
    ("windows",  "Windows & Active Directory", "#5ab0f0", "PowerShell, AD, GPO, DNS/DHCP, partages"),
    ("reseau",   "Réseau",                     "#4fd1a5", "Modèles, adressage, Cisco, VLAN, routage, diagnostic"),
    ("virtu",    "Virtualisation & conteneurs", "#b892ff", "Docker, Compose, Proxmox, Hyper-V"),
    ("secu",     "Cybersécurité",              "#ff7a7a", "Durcissement, pare-feu, TLS, incidents, SIEM"),
    ("stockage", "Stockage & sauvegarde",      "#7fd4e8", "3-2-1, rsync, restic, Samba, NFS, RAID"),
    ("web",      "Services web",               "#f59ec8", "Apache, Nginx, reverse proxy, Let's Encrypt"),
    ("scripts",  "Scripts & automatisation",   "#c3d96b", "Bash, PowerShell, Python, regex, Git"),
    ("methodo",  "Méthodes",                   "#d9b48f", "Dépannage, changements, mise en service, documentation"),
]

ENTETE = re.compile(r"^=== (.+?) \| (.+?) \| (.+?) \| (.+)$", re.M)


def lire_fiches():
    fiches = []
    for cid, *_ in CATEGORIES:
        texte = (FICHES / f"{cid}.md").read_text(encoding="utf-8")
        blocs = ENTETE.split(texte)[1:]
        for i in range(0, len(blocs), 5):
            fid, titre, resume, tags, corps = [b.strip() for b in blocs[i:i + 5]]
            fiches.append({"id": fid, "cat": cid, "titre": titre, "resume": resume,
                           "tags": [t.strip() for t in tags.split(",")], "md": corps})
    ids = [f["id"] for f in fiches]
    doublons = {i for i in ids if ids.count(i) > 1}
    if doublons:
        sys.exit(f"Identifiants en double : {doublons}")
    return fiches


def rendre(md):
    md = md.replace("\\|", "|")  # le wiki (GFM) veut \| dans les tableaux, pas Python-Markdown
    html = markdown.markdown(md, extensions=["tables", "fenced_code", "sane_lists"], output_format="html")
    # sections pour la table des matières
    sections = []
    def ancre(m):
        txt = re.sub(r"<[^>]+>", "", m.group(1))
        a = "s-" + re.sub(r"[^a-z0-9]+", "-", txt.lower()).strip("-")
        sections.append({"a": a, "t": txt})
        return f'<h2 id="{a}">{m.group(1)}</h2>'
    html = re.sub(r"<h2>(.+?)</h2>", ancre, html)
    html = html.replace("<li>[ ] ", '<li class="todo">')
    return html, sections


def texte_brut(html):
    t = re.sub(r"<[^>]+>", " ", html)
    t = re.sub(r"&[a-z#0-9]+;", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def lire_glossaire(ids):
    termes = []
    for ligne in (FICHES / "glossaire.txt").read_text(encoding="utf-8").splitlines():
        if not ligne.strip():
            continue
        parts = [p.strip() for p in ligne.split("::")]
        terme, definition = parts[0], parts[1]
        lien = parts[2] if len(parts) > 2 else ""
        if lien and lien not in ids:
            sys.exit(f"Glossaire : « {terme} » renvoie vers une fiche inconnue : {lien}")
        termes.append({"t": terme, "d": definition, "f": lien})
    return sorted(termes, key=lambda x: lettre(x["t"]) + x["t"].lower())


def lettre(t):
    c = t[0].upper()
    return c if "A" <= c <= "Z" else "#"


def main():
    fiches = lire_fiches()
    ids = {f["id"] for f in fiches}
    for f in fiches:
        f["html"], f["sections"] = rendre(f["md"])
        f["plein"] = texte_brut(f["html"])
    gloss = lire_glossaire(ids)
    SORTIE.mkdir(exist_ok=True)

    donnees = {
        "categories": [{"id": c, "nom": n, "couleur": col, "desc": d} for c, n, col, d in CATEGORIES],
        "fiches": [{k: f[k] for k in ("id", "cat", "titre", "resume", "tags", "html", "sections", "plein")} for f in fiches],
        "glossaire": gloss,
    }
    (SORTIE / "base.json").write_text(json.dumps(donnees, ensure_ascii=False), encoding="utf-8")  # pour le serveur
    gabarit = (RACINE / "outils" / "portail.html").read_text(encoding="utf-8")
    js = json.dumps(donnees, ensure_ascii=False).replace("</", "<\\/")
    (SORTIE / "index.html").write_text(gabarit.replace("/*__DONNEES__*/null", js), encoding="utf-8")

    # Import BookStack : une étagère, un livre par catégorie, une page par fiche + le glossaire
    gl_md = "\n".join(f"**{g['t']}** : {g['d']}  " for g in gloss)
    livres = [{"nom": n, "desc": d,
               "pages": [{"nom": f["titre"], "md": f"> {f['resume']}\n\n{f['md']}", "tags": f["tags"]}
                         for f in fiches if f["cat"] == c]}
              for c, n, _, d in CATEGORIES]
    livres.append({"nom": "Glossaire A–Z", "desc": "Les termes et sigles à connaître",
                   "pages": [{"nom": "Glossaire A–Z", "md": gl_md, "tags": ["glossaire"]}]})
    (SORTIE / "import-bookstack.json").write_text(json.dumps({"etagere": "Codexyon : référence technique",
                                                                "livres": livres}, ensure_ascii=False, indent=1),
                                                   encoding="utf-8")
    print(f"{len(fiches)} fiches, {len(gloss)} termes, {len(CATEGORIES)} catégories")
    print("→", SORTIE / "index.html", f"({(SORTIE / 'index.html').stat().st_size // 1024} Ko)")


if __name__ == "__main__":
    main()
