#!/usr/bin/env python3
"""
Codexyon — documentation technique d'équipe, avec ses propres comptes utilisateurs.

  python main.py                  lance le serveur
  python main.py --initialiser    crée la clé de données et le compte administrateur principal (mot de passe : CODEX_ADMIN_MDP)
  python main.py --admin-mdp      change le mot de passe du compte administrateur principal (CODEX_ADMIN_MDP)

Configuration : fichier JSON (CODEX_CONFIG, défaut /etc/codexyon/config.json), voir config.example.json.
"""
import base64, html, io, ipaddress, json, os, re, secrets, sys, tarfile, threading, time, zipfile
from pathlib import Path

import markdown
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

APPDIR = Path(__file__).resolve().parent
CONFIG_FICHIER = Path(os.environ.get("CODEX_CONFIG", "/etc/codexyon/config.json"))

DEFAUT = {
    "nom": "Codexyon",
    "couleur": "#7ea6ff",
    "hote": "0.0.0.0",
    "port": 8086,
    "donnees": "/var/lib/codexyon",
    "fichier_cle": "/etc/codexyon/cle-donnees",
    "reseaux_autorises": ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8", "::1/128", "fc00::/7"],
    "proxys_de_confiance": [],
    "cookie_securise": False,
    "session_duree_heures": 8,
    "session_inactivite_minutes": 30,
    "essais_max": 5,
    "blocage_minutes": 5,
    "admin_principal": {"identifiant": "admin"},
    "mots_de_passe": {"longueur_min": 12},
}


def fusion(base, ajout):
    out = dict(base)
    for k, v in (ajout or {}).items():
        out[k] = fusion(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


def charger_config():
    cfg = DEFAUT
    if CONFIG_FICHIER.exists():
        cfg = fusion(DEFAUT, json.loads(CONFIG_FICHIER.read_text(encoding="utf-8")))
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", cfg["couleur"]):
        cfg["couleur"] = DEFAUT["couleur"]
    cfg["nom"] = str(cfg["nom"]).strip()[:40] or "Codexyon"
    return cfg


CFG = charger_config()
DATA = Path(os.environ.get("CODEX_DATA", CFG["donnees"]))
MEMOS = DATA / "memos.enc"
ADMIN = DATA / "admin.json"
COMPTES = DATA / "utilisateurs.json"
AUDIT = DATA / "audit.log"
IMAGES = DATA / "images"
FICHIERS = DATA / "fichiers"
REGLAGES = DATA / "reglages.json"
ROLES = ("lecteur", "redacteur", "admin", "tout")   # « tout » : tous les droits, et lui seul gère les comptes admin et tout
ROLES_PROTEGES = ("admin", "tout")

def peut_gerer(moi, role):
    """Un administrateur gère les lecteurs et rédacteurs ; seul « tout » gère les administrateurs et les « tout »."""
    return moi["role"] == "tout" or role not in ROLES_PROTEGES

# ----------------------------------------------------------------- chiffrement (clé serveur)
def b64(b): return base64.b64encode(b).decode()
def unb64(t): return base64.b64decode(t)

def chiffrer(cle, donnees: bytes) -> dict:
    iv = os.urandom(12)
    return {"v": 1, "iv": b64(iv), "ct": b64(AESGCM(cle).encrypt(iv, donnees, None))}

def dechiffrer(cle, b: dict) -> bytes:
    return AESGCM(cle).decrypt(unb64(b["iv"]), unb64(b["ct"]), None)

def ecrire(chemin: Path, contenu: str, mode=0o600):
    tmp = chemin.with_suffix(chemin.suffix + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(contenu); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, chemin)

def lire_cle():
    f = Path(os.environ.get("CODEX_FICHIER_CLE", CFG["fichier_cle"]))
    cle = unb64(f.read_text().strip())
    if len(cle) != 32:
        raise SystemExit(f"Clé de données invalide : {f}")
    return cle

def lire_memos(cle):
    d = json.loads(dechiffrer(cle, json.loads(MEMOS.read_text()))) if MEMOS.exists() else {}
    d.setdefault("memos", []); d.setdefault("categories", []); d.pop("masques", None)
    change = False
    if not d.get("demo_installee"):          # une seule fois : la démo devient du contenu ordinaire, modifiable
        installer_demo(d); change = True
    connus = {c["id"] for c in d["categories"]}
    for cid in sorted({m["cat"] for m in d["memos"]} - connus):   # mémo rangé dans un domaine disparu : on le recrée
        d["categories"].append({"id": cid, "nom": cid.replace("-", " ").capitalize(), "couleur": "#8fd3ff", "desc": "Domaine recréé automatiquement"})
        change = True
    if change: ecrire_memos(cle, d)
    return d

def installer_demo(d):
    """Copie les domaines et fiches de démonstration (contenu/base.json) dans les données de l'équipe.
    Ensuite l'administrateur les modifie ou les supprime comme les autres ; ils ne reviennent pas."""
    b = json.loads((APPDIR / "contenu" / "base.json").read_text(encoding="utf-8"))
    t = int(time.time())
    par_nom = {c["nom"].lower(): c["id"] for c in d["categories"]}
    ids_cat = {c["id"] for c in d["categories"]}
    correspondance = {}
    for c in b["categories"]:
        if c["nom"].lower() in par_nom: correspondance[c["id"]] = par_nom[c["nom"].lower()]; continue
        cid = c["id"] if c["id"] not in ids_cat else "equipe-" + secrets.token_hex(4)
        d["categories"].append({"id": cid, "nom": c["nom"], "couleur": c["couleur"], "desc": c.get("desc", "")})
        correspondance[c["id"]] = cid
    ids_memo = {m["id"] for m in d["memos"]}
    for f in b["fiches"]:
        if f["id"] in ids_memo: continue
        d["memos"].append({"id": f["id"], "cat": correspondance[f["cat"]], "titre": f["titre"], "resume": f.get("resume", ""),
                           "tags": f.get("tags", []), "md": f["md"], "cree": t, "modifie": t,
                           "auteur": "", "auteur_nom": "Démonstration", "modifie_par": "Démonstration", "demo": True})
    d["demo_installee"] = True

def ecrire_memos(cle, obj, versions=20):
    if MEMOS.exists():
        for i in range(versions - 1, 0, -1):
            a, b = MEMOS.with_suffix(f".enc.{i}"), MEMOS.with_suffix(f".enc.{i + 1}")
            if a.exists(): os.replace(a, b)
        os.replace(MEMOS, MEMOS.with_suffix(".enc.1"))
    ecrire(MEMOS, json.dumps(chiffrer(cle, json.dumps(obj, ensure_ascii=False).encode())))

# ----------------------------------------------------------------- journal d'audit (JSON, une ligne par évènement)
VERROU_AUDIT = threading.Lock()
def audit(action, utilisateur="", ip="", **details):
    ligne = json.dumps({"t": int(time.time()), "action": action, "utilisateur": utilisateur, "ip": ip, **details}, ensure_ascii=False)
    with VERROU_AUDIT:
        with open(AUDIT, "a", encoding="utf-8") as f:
            f.write(ligne + "\n")
    print("AUDIT " + ligne, flush=True)   # aussi dans journalctl / docker logs → SIEM

# ----------------------------------------------------------------- compte administrateur principal (créé à l'installation)
def hacher(mdp, sel): return Scrypt(salt=sel, length=32, n=2**15, r=8, p=1).derive(mdp.encode())

def definir_admin(mdp):
    if len(mdp) < 12:
        raise SystemExit("Mot de passe du compte administrateur : 12 caractères minimum.")
    sel = os.urandom(16)
    ecrire(ADMIN, json.dumps({"sel": b64(sel), "hash": b64(hacher(mdp, sel))}))

def verifier_admin(identifiant, mdp):
    ident = CFG["admin_principal"]["identifiant"]
    if not mdp or not ADMIN.exists() or identifiant.lower() != ident.lower():
        return None
    d = json.loads(ADMIN.read_text())
    if secrets.compare_digest(hacher(mdp, unb64(d["sel"])), unb64(d["hash"])):
        return {"login": ident, "nom": "Administrateur principal", "role": "tout", "source": "principal"}
    return None

# ----------------------------------------------------------------- comptes créés dans le panneau Utilisateurs
LOGIN_OK = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._\-]{1,63}")
VERROU_COMPTES = threading.Lock()

def lire_comptes():
    if not COMPTES.exists():
        return {"comptes": {}}
    d = json.loads(COMPTES.read_text(encoding="utf-8"))
    d.setdefault("comptes", {})
    return d

def ecrire_comptes(d):
    ecrire(COMPTES, json.dumps(d, ensure_ascii=False, indent=1))

def mdp_temporaire():
    # 16 caractères lisibles (sans 0/O, 1/l/I), 3 groupes séparés par des tirets
    alphabet = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKMNPQRSTUVWXYZ23456789"
    brut = "".join(secrets.choice(alphabet) for _ in range(15))
    return "-".join((brut[:5], brut[5:10], brut[10:]))

def regle_mdp(mdp):
    n = max(12, int(CFG["mots_de_passe"]["longueur_min"]))
    if len(mdp) < n:
        raise HTTPException(400, f"Le mot de passe doit faire au moins {n} caractères")
    if len(set(mdp)) < 5:
        raise HTTPException(400, "Mot de passe trop simple")

def verifier_local(login, mdp):
    if not mdp:
        return None
    with VERROU_COMPTES:
        c = lire_comptes()["comptes"].get(login.lower())
    if not c or not c.get("actif"):
        return None
    if not secrets.compare_digest(hacher(mdp, unb64(c["sel"])), unb64(c["hash"])):
        return None
    return {"login": c["login"], "nom": c["nom"], "role": c["role"], "source": "compte", "doit_changer": bool(c.get("doit_changer"))}

def noter_connexion(u):
    with VERROU_COMPTES:
        d = lire_comptes(); t = int(time.time())
        if u["source"] != "compte" or u["login"].lower() not in d["comptes"]:
            return
        d["comptes"][u["login"].lower()]["derniere_connexion"] = t
        ecrire_comptes(d)

def fermer_sessions(login, sauf=None):
    with ETAT.verrou:
        for j, s in list(ETAT.sessions.items()):
            if s["u"]["login"].lower() == login.lower() and s["u"]["source"] == "compte" and j != sauf:
                del ETAT.sessions[j]

# ----------------------------------------------------------------- styles sur une partie du texte
STYLES_TEXTE = {"systeme", "serif", "mono", "lisible", "petite", "grande", "tresgrande",
                "rouge", "orange", "vert", "bleu", "violet", "surligne", "souligne"}
MOTIF_STYLE = re.compile(r"\{\{([a-z]+(?: [a-z]+){0,5})\|(.{1,2000}?)\}\}", re.S)

def styler(sortie):
    """{{serif grande|texte}} devient un <span> à classes connues ; rien n'est touché dans les blocs de code."""
    def un(m):
        mots = m.group(1).split()
        if not all(x in STYLES_TEXTE for x in mots): return m.group(0)
        return '<span class="' + " ".join("t-" + x for x in mots) + '">' + m.group(2) + "</span>"
    morceaux = re.split(r"(<pre[\s\S]*?</pre>|<code[\s\S]*?</code>)", sortie)
    return "".join(x if i % 2 else MOTIF_STYLE.sub(un, x) for i, x in enumerate(morceaux))

# ----------------------------------------------------------------- rendu markdown (HTML brut désactivé)
def rendre(md_txt: str):
    md = markdown.Markdown(extensions=["tables", "fenced_code", "sane_lists"], output_format="html")
    md.preprocessors.deregister("html_block")
    md.inlinePatterns.deregister("html")
    sortie = md.convert(md_txt.replace("\\|", "|"))
    sortie = re.sub(r'href="\s*(javascript|data|vbscript):[^"]*"', 'href="#"', sortie, flags=re.I)
    sortie = styler(sortie)
    # images : seulement celles envoyées dans l'appli (/api/images/…), chargées à la demande
    sortie = re.sub(r'<img ([^>]*?)src="(?!/api/images/[A-Za-z0-9_-]{16,40}")[^"]*"', r'<img \1src=""', sortie)
    sortie = sortie.replace("<img ", '<img loading="lazy" ')
    sections = []
    def ancre(m):
        txt = re.sub(r"<[^>]+>", "", m.group(1))
        a = "s-" + (re.sub(r"[^a-z0-9]+", "-", txt.lower()).strip("-") or str(len(sections)))
        sections.append({"a": a, "t": html.unescape(txt)})
        return f'<h2 id="{a}">{m.group(1)}</h2>'
    sortie = re.sub(r"<h2>(.+?)</h2>", ancre, sortie).replace("<li>[ ] ", '<li class="todo">')
    plein = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", sortie))).strip()
    return sortie, sections, plein

# ----------------------------------------------------------------- application web
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(GZipMiddleware, minimum_size=1000)
COOKIE = "codex_session"
RESEAUX = [ipaddress.ip_network(r) for r in CFG["reseaux_autorises"]]
PROXYS = [ipaddress.ip_network(r) for r in CFG["proxys_de_confiance"]]


class Etat:
    def __init__(self):
        self.verrou = threading.Lock()
        self.sessions = {}      # jeton -> {"u": utilisateur, "debut", "vu"}
        self.echecs = {}        # clé (ip ou login) -> [nb, depuis]
        self.cle = None
        self.base = None
        self.rendu = {}
ETAT = Etat()


def ip_client(request: Request):
    ip = request.client.host if request.client else ""
    try:
        if PROXYS and any(ipaddress.ip_address(ip) in n for n in PROXYS):
            # on lit X-Forwarded-For de droite à gauche : la dernière adresse qui n'est pas un proxy de confiance
            # est celle que le proxy a vue ; les adresses plus à gauche peuvent être inventées par le visiteur
            for fw in reversed([x.strip() for x in request.headers.get("x-forwarded-for", "").split(",") if x.strip()]):
                a = ipaddress.ip_address(fw)
                if not any(a in n for n in PROXYS): return fw
            reel = request.headers.get("x-real-ip", "").strip()
            if reel:
                ipaddress.ip_address(reel); return reel
    except ValueError:
        pass
    return ip


@app.middleware("http")
async def securite(request: Request, call_next):
    ip = ip_client(request)
    try:
        ok = any(ipaddress.ip_address(ip) in n for n in RESEAUX)
    except ValueError:
        ok = False
    if not ok:
        return JSONResponse({"detail": "Accès refusé depuis ce réseau"}, status_code=403)
    if request.method not in ("GET", "HEAD") and request.headers.get("x-codex") != "1":
        return JSONResponse({"detail": "Requête refusée"}, status_code=403)
    rep = await call_next(request)
    p = request.url.path
    rep.headers.update({
        "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer",
        "Cache-Control": "public, max-age=31536000, immutable" if p.startswith(("/fonts/", "/icones/"))
                         else "private, max-age=86400" if p.startswith(("/api/images/", "/api/fichiers/"))
                         else "no-cache" if p == "/" else "private, no-cache" if p == "/api/donnees" else "no-store",
        "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; font-src 'self'; img-src 'self' data:; connect-src 'self'; manifest-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
    })
    if p.startswith("/api/fichiers/") and request.query_params.get("voir"):
        rep.headers["X-Frame-Options"] = "SAMEORIGIN"; rep.headers["Content-Security-Policy"] = "frame-ancestors 'self'"
    if CFG["cookie_securise"]:
        rep.headers["Strict-Transport-Security"] = "max-age=31536000"
    return rep


def utilisateur(request: Request, role_min="lecteur", changement_ok=False):
    t = time.time()
    with ETAT.verrou:
        for j, s in list(ETAT.sessions.items()):
            if t - s["debut"] > CFG["session_duree_heures"] * 3600 or t - s["vu"] > CFG["session_inactivite_minutes"] * 60:
                del ETAT.sessions[j]
        s = ETAT.sessions.get(request.cookies.get(COOKIE, ""))
        if not s:
            raise HTTPException(401, "Connexion requise")
        s["vu"] = t
        u = s["u"]
    if u.get("doit_changer") and not changement_ok:
        raise HTTPException(428, "Change ton mot de passe temporaire pour continuer")
    if ROLES.index(u["role"]) < ROLES.index(role_min):
        raise HTTPException(403, "Ton rôle ne permet pas cette action")
    return u


def cle():
    if ETAT.cle is None:
        ETAT.cle = lire_cle()
    return ETAT.cle


def base():
    if ETAT.base is None:
        ETAT.base = json.loads((APPDIR / "contenu" / "base.json").read_text(encoding="utf-8"))
    return ETAT.base


# ----------------------------------------------------------------- réglages modifiables dans Paramètres (apparence, sauvegarde réseau)
VERROU_REGLAGES = threading.Lock()

def lire_reglages():
    try: return json.loads(REGLAGES.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError): return {}

def ecrire_reglages(r):
    ecrire(REGLAGES, json.dumps(r, ensure_ascii=False, indent=1))

def apparence():
    a = lire_reglages().get("apparence", {})
    nom = str(a.get("nom") or CFG["nom"]).strip()[:40] or "Codexyon"
    couleur = a.get("couleur") if re.fullmatch(r"#[0-9a-fA-F]{6}", str(a.get("couleur", ""))) else CFG["couleur"]
    return nom, couleur

PAGE = {}
@app.get("/", response_class=HTMLResponse)
def page(request: Request):
    nom, couleur = apparence()
    if (nom, couleur) not in PAGE:
        PAGE.clear()
        PAGE[nom, couleur] = ((APPDIR / "static" / "index.html").read_text(encoding="utf-8")
                .replace("__NOM_APPLI__", html.escape(nom)).replace("__INITIALE__", html.escape(nom[0].upper()))
                .replace("--accent:#7ea6ff", "--accent:" + couleur).replace("--accent:#3c63d6", "--accent:" + couleur))
    import hashlib
    contenu = PAGE[nom, couleur]
    etag = '"' + hashlib.sha256(contenu.encode()).hexdigest()[:24] + '"'
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers={"ETag": etag})
    return HTMLResponse(contenu, headers={"ETag": etag})


def fichiers(dossier, ext):
    d = APPDIR / "static" / dossier
    return {p.name for p in d.glob("*" + ext)} if d.is_dir() else set()
POLICES, ICONES = fichiers("fonts", ".woff2"), fichiers("icones", ".png")

@app.get("/fonts/{nom}")
def police(nom: str):
    if nom not in POLICES: raise HTTPException(404)
    return FileResponse(APPDIR / "static" / "fonts" / nom, media_type="font/woff2")

@app.get("/icones/{nom}")
def icone(nom: str):
    if nom not in ICONES: raise HTTPException(404)
    return FileResponse(APPDIR / "static" / "icones" / nom, media_type="image/png")

@app.get("/manifest.webmanifest")
def manifeste():
    nom = apparence()[0]
    return JSONResponse({"name": nom, "short_name": nom[:12], "start_url": "/", "scope": "/", "display": "standalone",
                         "background_color": "#0d1117", "theme_color": "#0d1117", "lang": "fr",
                         "icons": [{"src": f"/icones/icone-{t}.png", "sizes": f"{t}x{t}", "type": "image/png", "purpose": "any maskable"}
                                   for t in (192, 512)]}, media_type="application/manifest+json")


@app.get("/api/session")
def session(request: Request):
    try:
        u = utilisateur(request, changement_ok=True)
        return {"connecte": True, "utilisateur": u, "nom_appli": apparence()[0]}
    except HTTPException:
        return {"connecte": False, "nom_appli": apparence()[0]}


def trop_essais(cles):
    t = time.time()
    for k in cles:
        nb, depuis = ETAT.echecs.get(k, [0, 0])
        if nb >= CFG["essais_max"] and t - depuis < CFG["blocage_minutes"] * 60:
            return int(CFG["blocage_minutes"] * 60 - (t - depuis)) // 60 + 1
    return 0

def compter_echec(cles):
    t = time.time()
    for k in cles:
        nb, depuis = ETAT.echecs.get(k, [0, 0])
        ETAT.echecs[k] = [nb + 1 if t - depuis < CFG["blocage_minutes"] * 60 else 1, t]


@app.post("/api/connexion")
def connexion(b: dict, request: Request, response: Response):
    ip = ip_client(request)
    login = str(b.get("identifiant", "")).strip()
    mdp = str(b.get("mdp", ""))
    cles = ["ip:" + ip, "login:" + login.lower()]
    with ETAT.verrou:
        reste = trop_essais(cles)
    if reste:
        audit("connexion_bloquee", login, ip)
        raise HTTPException(429, f"Trop d'essais. Réessaie dans {reste} min.")
    u = verifier_admin(login, mdp) or verifier_local(login, mdp)
    if not u:
        with ETAT.verrou:
            compter_echec(cles)
        audit("connexion_echec", login, ip)
        raise HTTPException(401, "Identifiant ou mot de passe incorrect")
    with ETAT.verrou:
        for k in cles: ETAT.echecs.pop(k, None)
        jeton = secrets.token_urlsafe(32)
        ETAT.sessions[jeton] = {"u": u, "debut": time.time(), "vu": time.time()}
    audit("connexion", u["login"], ip, role=u["role"], source=u["source"])
    noter_connexion(u)
    response.set_cookie(COOKIE, jeton, httponly=True, samesite="strict", secure=CFG["cookie_securise"],
                        max_age=CFG["session_duree_heures"] * 3600, path="/")
    return {"ok": True, "utilisateur": u}


@app.post("/api/deconnexion")
def deconnexion(request: Request, response: Response):
    with ETAT.verrou:
        s = ETAT.sessions.pop(request.cookies.get(COOKIE, ""), None)
    if s: audit("deconnexion", s["u"]["login"], ip_client(request))
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


# ----------------------------------------------------------------- accès par domaine
ACCES = {"tous": "lecteur", "redacteurs": "redacteur", "admins": "admin"}

def voit(u, c):
    """Ce rôle peut-il voir ce domaine ?"""
    return ROLES.index(u["role"]) >= ROLES.index(ACCES.get((c or {}).get("acces", "tous"), "lecteur"))

def domaines_visibles(u, perso):
    return {c["id"] for c in perso["categories"] if voit(u, c)}

def memo_accessible(u, perso, mid):
    m = next((x for x in perso["memos"] if x["id"] == mid), None)
    if not m or m["cat"] not in domaines_visibles(u, perso): raise HTTPException(404, "Mémo introuvable")
    return m


def memo_public(m):
    k = (m["id"], m["modifie"])
    if k not in ETAT.rendu:
        if len(ETAT.rendu) > 2000: ETAT.rendu.clear()
        ETAT.rendu[k] = rendre(m["md"])
    h, sections, plein = ETAT.rendu[k]
    joints = re.findall(r"/api/fichiers/([A-Za-z0-9_-]{16,40})", m["md"])
    if joints: plein = plein + " " + " ".join(texte_fichier(x) for x in dict.fromkeys(joints))
    return {**{x: m.get(x) for x in ("id", "cat", "titre", "resume", "tags", "cree", "modifie", "auteur", "auteur_nom", "modifie_par")},
            "md": m["md"], "html": h, "sections": sections, "plein": plein, "perso": True, "demo": bool(m.get("demo")),
            "police": m.get("police", ""), "taille": m.get("taille", ""),
            "versions": len(m.get("historique", []))}


@app.get("/api/donnees")
def donnees(request: Request):
    u = utilisateur(request)
    with ETAT.verrou:
        perso = lire_memos(cle())
    vus = domaines_visibles(u, perso)
    memos = [m for m in perso["memos"] if m["cat"] in vus]
    ids = {m["id"] for m in memos}
    corps = json.dumps({"categories": [dict(c, perso=True) for c in perso["categories"] if c["id"] in vus],
            "fiches": [memo_public(m) for m in memos],
            # glossaire : un terme dont la fiche a été supprimée reste, sans le lien
            "glossaire": [g if not g.get("f") or g["f"] in ids else dict(g, f="") for g in base()["glossaire"]]},
            ensure_ascii=False, separators=(",", ":")).encode()
    import hashlib
    etag = '"' + hashlib.sha256(corps + u["login"].encode()).hexdigest()[:24] + '"'
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers={"ETag": etag})
    return Response(corps, media_type="application/json", headers={"ETag": etag})


COULEURS = ["#8fd3ff", "#ffb86b", "#9ef0b0", "#ff9ecf", "#c7b3ff", "#f5e07a", "#7ee0d0", "#ffa3a3"]

def valider(b, perso, u):
    titre = str(b.get("titre", "")).strip()
    if not 2 <= len(titre) <= 120: raise HTTPException(400, "Le titre doit faire entre 2 et 120 caractères")
    md_txt = str(b.get("md", ""))
    if not md_txt.strip(): raise HTTPException(400, "Le contenu est vide")
    if len(md_txt) > 200_000: raise HTTPException(400, "Contenu trop long (200 000 caractères maximum)")
    cats = perso["categories"]
    cat, nouvelle = str(b.get("cat", "")).strip(), str(b.get("nouvelle_cat", "")).strip()
    if nouvelle:
        if len(nouvelle) > 60: raise HTTPException(400, "Nom de domaine trop long")
        ex = next((c for c in cats if c["nom"].lower() == nouvelle.lower()), None)
        if ex: cat = ex["id"]
        else:
            cat = "equipe-" + secrets.token_hex(4)
            perso["categories"].append({"id": cat, "nom": nouvelle, "couleur": COULEURS[len(perso["categories"]) % len(COULEURS)], "desc": "Mémos de l'équipe"})
    if cat not in domaines_visibles(u, perso): raise HTTPException(400, "Choisis un domaine")
    tags = [t.strip()[:40] for t in str(b.get("tags", "")).split(",") if t.strip()][:12]
    police, taille = str(b.get("police", "")), str(b.get("taille", ""))
    return {"titre": titre, "cat": cat, "resume": str(b.get("resume", "")).strip()[:300], "tags": tags, "md": md_txt,
            "police": police if police in ("systeme", "serif", "mono", "lisible") else "",
            "taille": taille if taille in ("petite", "grande", "tresgrande") else ""}

def nettoyer_categories(perso):
    """Les domaines de l'équipe restent, même vides : on les supprime dans le menu Domaines."""


@app.post("/api/memos")
def memo_creer(b: dict, request: Request):
    u = utilisateur(request, "redacteur")
    with ETAT.verrou:
        perso = lire_memos(cle())
        m = valider(b, perso, u)
        t = int(time.time())
        m.update(id="memo-" + secrets.token_hex(5), cree=t, modifie=t, auteur=u["login"], auteur_nom=u["nom"], modifie_par=u["nom"])
        perso["memos"].append(m)
        ecrire_memos(cle(), perso)
    audit("memo_creation", u["login"], ip_client(request), memo=m["id"])
    return {"ok": True, "id": m["id"]}


@app.put("/api/memos/{mid}")
def memo_modifier(mid: str, b: dict, request: Request):
    u = utilisateur(request, "redacteur")
    with ETAT.verrou:
        perso = lire_memos(cle())
        m = memo_accessible(u, perso, mid)
        nouveau = valider(b, perso, u)
        garder_version(m)
        m.update(nouveau, modifie=int(time.time()), modifie_par=u["nom"])
        m.pop("demo", None)                      # modifié par l'équipe : ce n'est plus une fiche de démonstration
        nettoyer_categories(perso)
        ecrire_memos(cle(), perso)
    audit("memo_modification", u["login"], ip_client(request), memo=mid)
    return {"ok": True, "id": mid}


@app.delete("/api/memos/{mid}")
def memo_supprimer(mid: str, request: Request):
    u = utilisateur(request, "redacteur")
    with ETAT.verrou:
        perso = lire_memos(cle())
        m = memo_accessible(u, perso, mid)
        if ROLES.index(u["role"]) < ROLES.index("admin") and m.get("auteur") != u["login"]:
            raise HTTPException(403, "Seul son auteur ou un administrateur peut supprimer ce mémo")
        perso["memos"] = [x for x in perso["memos"] if x["id"] != mid]
        nettoyer_categories(perso)
        ecrire_memos(cle(), perso)
    audit("memo_suppression", u["login"], ip_client(request), memo=mid)
    return {"ok": True}


# ----------------------------------------------------------------- historique d'un mémo (20 versions)
CHAMPS_VERSION = ("titre", "cat", "resume", "tags", "md", "modifie", "modifie_par")

def garder_version(m):
    h = m.setdefault("historique", [])
    h.insert(0, {k: m.get(k) for k in CHAMPS_VERSION})
    del h[20:]

@app.get("/api/memos/{mid}/historique")
def memo_historique(mid: str, request: Request):
    u = utilisateur(request, "redacteur")
    with ETAT.verrou:
        perso = lire_memos(cle())
        m = memo_accessible(u, perso, mid)
    return {"actuelle": {"modifie": m["modifie"], "modifie_par": m.get("modifie_par", "")},
            "versions": [{"n": i, "titre": v["titre"], "modifie": v.get("modifie"), "modifie_par": v.get("modifie_par", ""),
                          "html": rendre(v["md"])[0]} for i, v in enumerate(m.get("historique", []))]}

@app.post("/api/memos/{mid}/restaurer")
def memo_restaurer(mid: str, b: dict, request: Request):
    u = utilisateur(request, "redacteur")
    with ETAT.verrou:
        perso = lire_memos(cle())
        m = memo_accessible(u, perso, mid)
        h = m.get("historique", [])
        try: v = h[int(b.get("version", -1))]
        except (ValueError, IndexError): raise HTTPException(404, "Version introuvable")
        v = dict(v)
        if v["cat"] not in domaines_visibles(u, perso): v["cat"] = m["cat"]     # domaine supprimé depuis
        garder_version(m)
        m.update({k: v[k] for k in ("titre", "cat", "resume", "tags", "md")}, modifie=int(time.time()), modifie_par=u["nom"])
        m.pop("demo", None)
        ecrire_memos(cle(), perso)
    audit("memo_restauration", u["login"], ip_client(request), memo=mid)
    return {"ok": True}


# ----------------------------------------------------------------- images des mémos (chiffrées sur le disque)
TYPES_IMAGE = {"image/png": b"\x89PNG\r\n\x1a\n", "image/jpeg": b"\xff\xd8\xff", "image/gif": b"GIF8", "image/webp": b"RIFF"}
IMAGE_MAX = 5 * 1024 * 1024
ID_IMAGE = re.compile(r"[A-Za-z0-9_-]{16,40}")

@app.post("/api/images")
async def image_envoyer(request: Request):
    u = utilisateur(request, "redacteur")
    type_ = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if type_ not in TYPES_IMAGE: raise HTTPException(415, "Format accepté : PNG, JPEG, GIF ou WebP")
    if int(request.headers.get("content-length") or 0) > IMAGE_MAX: raise HTTPException(413, "Image trop lourde (5 Mo maximum)")
    donnees_img = await request.body()
    if len(donnees_img) > IMAGE_MAX: raise HTTPException(413, "Image trop lourde (5 Mo maximum)")
    if not donnees_img.startswith(TYPES_IMAGE[type_]) or (type_ == "image/webp" and donnees_img[8:12] != b"WEBP"):
        raise HTTPException(415, "Ce fichier n'est pas une image valide")
    iid = secrets.token_urlsafe(18)
    IMAGES.mkdir(mode=0o700, exist_ok=True)
    ecrire(IMAGES / f"{iid}.enc", json.dumps({"type": type_, **chiffrer(cle(), donnees_img)}))
    audit("image_envoi", u["login"], ip_client(request), image=iid, taille=len(donnees_img))
    return {"ok": True, "url": f"/api/images/{iid}"}

def lire_image(iid):
    f = IMAGES / f"{iid}.enc"
    if not ID_IMAGE.fullmatch(iid) or not f.exists(): raise HTTPException(404, "Image introuvable")
    d = json.loads(f.read_text())
    return d["type"], dechiffrer(cle(), d)

@app.get("/api/images/{iid}")
def image_lire(iid: str, request: Request):
    utilisateur(request)
    type_, contenu = lire_image(iid)
    return Response(contenu, media_type=type_)


# ----------------------------------------------------------------- pièces jointes (PDF, scripts, fichiers texte)
EXT_TEXTE = {"sh", "bash", "zsh", "ps1", "psm1", "bat", "cmd", "py", "pl", "rb", "js", "ts", "php", "sql", "conf", "cfg", "ini",
             "cnf", "yml", "yaml", "json", "xml", "toml", "env", "txt", "log", "md", "csv", "service", "timer", "nginx", "rules"}
FICHIER_MAX = 10 * 1024 * 1024
ID_FICHIER = re.compile(r"[A-Za-z0-9_-]{16,40}")

def nom_piece(brut):
    from urllib.parse import unquote
    n = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "-", unquote(brut or "")).strip(" .-")[:120]
    if not n or "." not in n: raise HTTPException(400, "Nom de fichier manquant")
    return n

@app.post("/api/fichiers")
async def fichier_envoyer(request: Request):
    u = utilisateur(request, "redacteur")
    nom = nom_piece(request.headers.get("x-nom"))
    ext = nom.rsplit(".", 1)[1].lower()
    if ext != "pdf" and ext not in EXT_TEXTE:
        raise HTTPException(415, "Formats acceptés : PDF, scripts (.sh, .ps1, .py…) et fichiers texte (.conf, .yml, .txt…)")
    if int(request.headers.get("content-length") or 0) > FICHIER_MAX: raise HTTPException(413, "Fichier trop lourd (10 Mo maximum)")
    contenu = await request.body()
    if not contenu: raise HTTPException(400, "Le fichier est vide")
    if len(contenu) > FICHIER_MAX: raise HTTPException(413, "Fichier trop lourd (10 Mo maximum)")
    if ext == "pdf":
        if not contenu.startswith(b"%PDF-"): raise HTTPException(415, "Ce fichier n'est pas un PDF valide")
        type_ = "application/pdf"
    else:
        if b"\x00" in contenu[:65536]: raise HTTPException(415, "Ce fichier n'est pas un fichier texte")
        try: contenu.decode("utf-8")
        except UnicodeDecodeError:
            try: contenu = contenu.decode("cp1252").encode("utf-8")      # scripts Windows
            except UnicodeDecodeError: raise HTTPException(415, "Encodage du texte non reconnu (UTF-8 attendu)")
        type_ = "text/plain"
    fid = secrets.token_urlsafe(18)
    FICHIERS.mkdir(mode=0o700, exist_ok=True)
    texte = extraire_texte(contenu, type_)
    ecrire(FICHIERS / f"{fid}.enc", json.dumps({"nom": nom, "type": type_, "taille": len(contenu), "cree": int(time.time()),
                                                 "texte": chiffrer(cle(), texte.encode()), **chiffrer(cle(), contenu)}))
    audit("fichier_envoi", u["login"], ip_client(request), fichier=fid, taille=len(contenu))
    return {"ok": True, "url": f"/api/fichiers/{fid}", "nom": nom, "taille": len(contenu)}

def extraire_texte(contenu, type_):
    if type_ == "text/plain": return contenu.decode("utf-8", "replace")[:300_000]
    try:
        from pypdf import PdfReader
        lecteur = PdfReader(io.BytesIO(contenu))
        return " ".join((p.extract_text() or "") for p in lecteur.pages[:300])[:300_000]
    except Exception:
        return ""                                            # PDF scanné, protégé ou pypdf absent : pas indexé

TEXTES = {}
def texte_fichier(fid):
    if fid not in TEXTES:
        try:
            d = json.loads((FICHIERS / f"{fid}.enc").read_text())
            TEXTES[fid] = dechiffrer(cle(), d["texte"]).decode() if "texte" in d else ""
        except Exception:
            TEXTES[fid] = ""
    return TEXTES[fid]

def lire_fichier(fid):
    f = FICHIERS / f"{fid}.enc"
    if not ID_FICHIER.fullmatch(fid) or not f.exists(): raise HTTPException(404, "Fichier introuvable")
    d = json.loads(f.read_text())
    return d["nom"], d["type"], dechiffrer(cle(), d)

@app.get("/api/fichiers/{fid}")
def fichier_lire(fid: str, request: Request, voir: int = 0):
    utilisateur(request)
    nom, type_, contenu = lire_fichier(fid)
    from urllib.parse import quote
    if voir and type_ == "text/plain":                       # contenu affiché dans la fiche
        return Response(contenu, media_type="text/plain; charset=utf-8")
    mode = "inline" if voir and type_ == "application/pdf" else "attachment"
    return Response(contenu, media_type=type_ if mode == "inline" else "application/octet-stream",
                    headers={"Content-Disposition": f"{mode}; filename*=UTF-8''{quote(nom)}"})


def taille_enc(d):
    return d.get("taille") or max(0, len(base64.b64decode(d.get("ct", ""))) - 16)

@app.get("/api/fichiers")
def fichiers_lister(request: Request):
    utilisateur(request, "admin")
    with ETAT.verrou:
        perso = lire_memos(cle())
    usage = {}
    for m in perso["memos"]:
        for x in set(re.findall(r"/api/(?:fichiers|images)/([A-Za-z0-9_-]{16,40})", m["md"])):
            usage.setdefault(x, []).append({"id": m["id"], "titre": m["titre"]})
    liste = []
    for dossier, genre in ((FICHIERS, "fichier"), (IMAGES, "image")):
        if not dossier.exists(): continue
        for f in dossier.glob("*.enc"):
            try: d = json.loads(f.read_text())
            except Exception: continue
            fid = f.stem
            liste.append({"id": fid, "genre": genre, "nom": d.get("nom") or f"image-{fid[:6]}", "type": d.get("type", ""),
                          "taille": taille_enc(d), "date": int(f.stat().st_mtime), "memos": usage.get(fid, [])})
    liste.sort(key=lambda x: -x["date"])
    return {"fichiers": liste}

@app.delete("/api/fichiers/{fid}")
def fichier_supprimer(fid: str, request: Request, genre: str = "fichier", force: int = 0):
    u = utilisateur(request, "admin")
    dossier = IMAGES if genre == "image" else FICHIERS
    f = dossier / f"{fid}.enc"
    if not ID_FICHIER.fullmatch(fid) or not f.exists(): raise HTTPException(404, "Fichier introuvable")
    with ETAT.verrou:
        perso = lire_memos(cle())
    utilise = [m["titre"] for m in perso["memos"] if fid in m["md"]]
    if utilise and not force: raise HTTPException(409, "Ce fichier est encore utilisé dans : " + ", ".join(utilise[:5]))
    f.unlink(); TEXTES.pop(fid, None)
    audit("fichier_suppression", u["login"], ip_client(request), fichier=fid, genre=genre)
    return {"ok": True}


# ----------------------------------------------------------------- export (.zip) et import (.md)
def nom_fichier(t):
    t = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "-", t).strip(" .-")
    return t[:80] or "sans-titre"

def en_markdown(m, liens_images=None):
    md = m["md"]
    if liens_images: md = re.sub(r"/api/images/([A-Za-z0-9_-]{16,40})", liens_images, md)
    entete = f"# {m['titre']}\n\n" + (f"> {m['resume']}\n\n" if m.get("resume") else "")
    pied = f"\n\n---\nMots-clés : {', '.join(m['tags'])}\n" if m.get("tags") else "\n"
    return entete + md.strip() + pied

def construire_export(perso):
    """Un .zip lisible sans l'appli : un dossier par domaine, un .md par mémo, et les images."""
    tampon = io.BytesIO(); images = set()
    ext = {"image/png": "png", "image/jpeg": "jpg", "image/gif": "gif", "image/webp": "webp"}
    with zipfile.ZipFile(tampon, "w", zipfile.ZIP_DEFLATED) as z:
        for c in perso["categories"]:
            dossier = nom_fichier(c["nom"]); pris = set()
            for m in (x for x in perso["memos"] if x["cat"] == c["id"]):
                nom = nom_fichier(m["titre"]); k = 2
                while nom.lower() in pris: nom = f"{nom_fichier(m['titre'])} ({k})"; k += 1
                pris.add(nom.lower())
                def lien(x):
                    images.add(x.group(1)); return f"../images/{x.group(1)}"
                texte = en_markdown(m, lien)
                def piece(x):
                    try:
                        n, _, contenu = lire_fichier(x.group(1))
                        chemin = f"fichiers/{x.group(1)[:8]}-{n}"
                        if chemin not in z.namelist(): z.writestr(chemin, contenu)
                        return "../" + chemin.replace(" ", "%20")
                    except HTTPException:
                        return x.group(0)
                texte = re.sub(r"/api/fichiers/([A-Za-z0-9_-]{16,40})", piece, texte)
                z.writestr(f"{dossier}/{nom}.md", texte)
        for iid in sorted(images):
            try:
                type_, contenu = lire_image(iid)
                z.writestr(f"images/{iid}.{ext[type_]}", contenu)
            except HTTPException:
                pass
    return tampon.getvalue()

def slug_appli():
    return re.sub(r"[^a-z0-9]+", "-", apparence()[0].lower()).strip("-") or "codexyon"

@app.get("/api/export")
def exporter(request: Request):
    u = utilisateur(request, "admin")
    with ETAT.verrou:
        perso = lire_memos(cle())
    contenu = construire_export(perso)
    audit("export", u["login"], ip_client(request), memos=len(perso["memos"]))
    nom = slug_appli()
    return Response(contenu, media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="{nom}-export-{time.strftime("%Y-%m-%d")}.zip"'})

@app.post("/api/import")
def importer(b: dict, request: Request):
    u = utilisateur(request, "redacteur")
    fichiers = b.get("fichiers") or []
    if not isinstance(fichiers, list) or not 1 <= len(fichiers) <= 50: raise HTTPException(400, "Choisis entre 1 et 50 fichiers .md")
    crees = []
    with ETAT.verrou:
        perso = lire_memos(cle())
        if str(b.get("cat", "")) not in domaines_visibles(u, perso): raise HTTPException(400, "Choisis un domaine")
        t = int(time.time())
        for f in fichiers:
            contenu = str((f or {}).get("contenu", "")).replace("\r\n", "\n")
            titre = re.sub(r"\.(md|markdown|txt)$", "", str((f or {}).get("nom", "")), flags=re.I).strip()
            premiere = re.match(r"\s*#\s+(.+?)\s*\n", contenu)
            if premiere: titre, contenu = premiere.group(1), contenu[premiere.end():]
            m = valider({"titre": titre[:120], "cat": b["cat"], "md": contenu}, perso, u)
            m.update(id="memo-" + secrets.token_hex(5), cree=t, modifie=t, auteur=u["login"], auteur_nom=u["nom"], modifie_par=u["nom"])
            perso["memos"].append(m); crees.append(m["id"])
        ecrire_memos(cle(), perso)
    audit("memo_import", u["login"], ip_client(request), nombre=len(crees))
    return {"ok": True, "crees": crees}


# ----------------------------------------------------------------- Paramètres : apparence
@app.put("/api/parametres/apparence")
def parametres_apparence(b: dict, request: Request):
    u = utilisateur(request, "tout")
    nom = re.sub(r"\s+", " ", str(b.get("nom", ""))).strip()
    couleur = str(b.get("couleur", "")).strip().lower()
    if not 2 <= len(nom) <= 40: raise HTTPException(400, "Le nom doit faire entre 2 et 40 caractères")
    if not re.fullmatch(r"#[0-9a-f]{6}", couleur): raise HTTPException(400, "Couleur invalide (format #rrggbb)")
    with VERROU_REGLAGES:
        r = lire_reglages(); r["apparence"] = {"nom": nom, "couleur": couleur}; ecrire_reglages(r)
    audit("parametres_apparence", u["login"], ip_client(request), nom=nom, couleur=couleur)
    return {"ok": True}


# ----------------------------------------------------------------- Paramètres : sauvegarde vers un partage réseau (SMB)
SAUV_DEFAUT = {"actif": False, "chemin": "", "utilisateur": "", "domaine": "", "mdp": None, "heure": "02:30", "jours": 14,
               "lisible": True, "complete": True, "dernier": None, "dernier_jour": ""}
VERROU_SMB = threading.Lock()

def conf_sauvegarde():
    return {**SAUV_DEFAUT, **lire_reglages().get("sauvegarde_reseau", {})}

def decouper_chemin(chemin):
    r"""\\serveur\partage\dossier (ou //serveur/partage/dossier) → (serveur, port, partage, [dossiers])."""
    parts = [x for x in re.split(r"[\\/]+", chemin.strip()) if x]
    if not re.match(r"^(\\\\|//)", chemin.strip()) or len(parts) < 2:
        raise HTTPException(400, "Chemin réseau attendu, par exemple \\\\192.168.1.20\\Sauvegardes\\documentation")
    hote, port = parts[0], 445
    m = re.fullmatch(r"([A-Za-z0-9._-]+)(?::(\d{1,5}))?", hote)
    if not m: raise HTTPException(400, "Nom ou adresse du serveur invalide")
    if m.group(2): port = int(m.group(2))
    for x in parts[1:]:
        if x in (".", "..") or re.search(r'[<>:"|?*\x00-\x1f]', x): raise HTTPException(400, "Le chemin contient un caractère interdit")
    return m.group(1), port, parts[1], parts[2:]

def valider_sauvegarde(b, actuelle):
    c = dict(actuelle)
    c["actif"] = bool(b.get("actif", c["actif"]))
    c["chemin"] = str(b.get("chemin", c["chemin"])).strip()[:300]
    c["utilisateur"] = str(b.get("utilisateur", c["utilisateur"])).strip()[:120]
    c["domaine"] = str(b.get("domaine", c["domaine"])).strip()[:120]
    c["heure"] = str(b.get("heure", c["heure"])).strip()
    c["lisible"] = bool(b.get("lisible", c["lisible"])); c["complete"] = bool(b.get("complete", c["complete"]))
    try: c["jours"] = int(b.get("jours", c["jours"]))
    except (TypeError, ValueError): raise HTTPException(400, "Nombre de jours invalide")
    if not 1 <= c["jours"] <= 365: raise HTTPException(400, "Garde entre 1 et 365 jours de sauvegardes")
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", c["heure"]): raise HTTPException(400, "Heure attendue au format HH:MM")
    if not (c["lisible"] or c["complete"]): raise HTTPException(400, "Choisis au moins un contenu à sauvegarder")
    if c["chemin"] or c["actif"]: decouper_chemin(c["chemin"])
    if c["actif"] and not c["utilisateur"]: raise HTTPException(400, "Indique l'identifiant du compte qui écrit sur le partage")
    if b.get("effacer_mdp"): c["mdp"] = None
    elif b.get("mdp"): c["mdp"] = chiffrer(cle(), str(b["mdp"]).encode())
    return c

def message_smb(e):
    t = f"{type(e).__name__} {e}"
    for motif, texte in (("LogonFailure", "Identifiant ou mot de passe refusé par le serveur"),
                         ("BadNetworkName", "Partage introuvable sur ce serveur (vérifie le nom du partage)"),
                         ("0xc000003a", "Partage ou dossier introuvable sur ce serveur (vérifie le chemin)"),
                         ("0xc0000034", "Partage ou dossier introuvable sur ce serveur (vérifie le chemin)"),
                         ("AccessDenied", "Accès refusé : ce compte n'a pas le droit d'écrire dans ce dossier"),
                         ("PasswordExpired", "Le mot de passe de ce compte a expiré"),
                         ("AccountDisabled", "Ce compte est désactivé sur le serveur"),
                         ("timed out", "Le serveur ne répond pas (adresse, pare-feu ou port 445 fermé)"),
                         ("Connection refused", "Connexion refusée (le partage de fichiers n'est pas actif sur ce serveur ?)"),
                         ("Name or service not known", "Nom de serveur inconnu"), ("No route to host", "Serveur injoignable depuis ce serveur"),
                         ("DiskFull", "Le disque du partage est plein")):
        if motif.lower() in t.lower(): return texte
    return "Erreur de connexion au partage : " + t[:180]

class PartageSMB:
    """Connexion à un partage Windows / Samba (SMB 2 ou 3), refermée à la sortie."""
    def __init__(self, conf, mdp=None):
        self.hote, self.port, self.partage, self.dossiers = decouper_chemin(conf["chemin"])
        if mdp is None: mdp = dechiffrer(cle(), conf["mdp"]).decode() if conf.get("mdp") else ""
        self.ident = (conf["domaine"] + "\\" + conf["utilisateur"]) if conf.get("domaine") else conf["utilisateur"]
        self.mdp = mdp
        self.base = "\\\\" + "\\".join([self.hote, self.partage] + self.dossiers)
    def __enter__(self):
        import smbclient
        self.smb = smbclient
        VERROU_SMB.acquire()
        try:
            smbclient.reset_connection_cache()
            smbclient.register_session(self.hote, username=self.ident or None, password=self.mdp or None, port=self.port, connection_timeout=10)
            smbclient.makedirs(self.base, exist_ok=True, port=self.port)
        except BaseException:
            self.__exit__(); raise
        return self
    def __exit__(self, *a):
        try: self.smb.reset_connection_cache()
        except Exception: pass
        VERROU_SMB.release()
    def chemin(self, nom): return self.base + "\\" + nom
    def ecrire(self, nom, donnees):
        with self.smb.open_file(self.chemin(nom), mode="wb", port=self.port) as f: f.write(donnees)
    def lister(self): return self.smb.listdir(self.base, port=self.port)
    def supprimer(self, nom): self.smb.remove(self.chemin(nom), port=self.port)

MOTIF_ARCHIVE = re.compile(r"^.+-(\d{4}-\d{2}-\d{2})_\d{6}-(memos\.zip|complete\.tar\.gz)$")

def archive_complete():
    """Le dossier des données (mémos chiffrés, images, comptes, journal), tel quel : restaurable, illisible sans la clé."""
    tampon = io.BytesIO()
    with ETAT.verrou, VERROU_COMPTES, tarfile.open(fileobj=tampon, mode="w:gz") as t:
        for f in sorted(DATA.rglob("*")):
            if f.is_file() and not f.name.endswith(".tmp"): t.add(f, arcname="data/" + str(f.relative_to(DATA)))
    return tampon.getvalue()

def faire_sauvegarde_reseau(qui="systeme"):
    conf = conf_sauvegarde(); t = int(time.time())
    horo = time.strftime("%Y-%m-%d_%H%M%S", time.localtime(t)); prefixe = slug_appli()
    resultat = {"t": t, "ok": False, "fichiers": [], "taille": 0, "message": ""}
    try:
        fichiers = []
        if conf["lisible"]:
            with ETAT.verrou: perso = lire_memos(cle())
            fichiers.append((f"{prefixe}-{horo}-memos.zip", construire_export(perso)))
        if conf["complete"]:
            fichiers.append((f"{prefixe}-{horo}-complete.tar.gz", archive_complete()))
        with PartageSMB(conf) as p:
            for nom, donnees in fichiers:
                p.ecrire(nom, donnees); resultat["fichiers"].append(nom); resultat["taille"] += len(donnees)
            limite = time.strftime("%Y-%m-%d", time.localtime(t - conf["jours"] * 86400))
            supprimes = 0
            for nom in p.lister():
                m = MOTIF_ARCHIVE.match(nom)
                if m and m.group(1) < limite and nom not in resultat["fichiers"]:
                    p.supprimer(nom); supprimes += 1
        resultat.update(ok=True, message=f"{len(fichiers)} fichier{'s' if len(fichiers) > 1 else ''} envoyé{'s' if len(fichiers) > 1 else ''}"
                        + (f", {supprimes} ancien{'s' if supprimes > 1 else ''} supprimé{'s' if supprimes > 1 else ''}" if supprimes else ""))
        audit("sauvegarde_reseau", qui, "", fichier=", ".join(resultat["fichiers"]), taille=f"{resultat['taille'] // 1024} Ko")
    except HTTPException as e:
        resultat["message"] = e.detail; audit("sauvegarde_reseau_echec", qui, "", erreur=e.detail)
    except Exception as e:
        resultat["message"] = message_smb(e); audit("sauvegarde_reseau_echec", qui, "", erreur=resultat["message"])
    with VERROU_REGLAGES:
        r = lire_reglages(); s_ = {**SAUV_DEFAUT, **r.get("sauvegarde_reseau", {})}
        s_["dernier"] = resultat; s_["dernier_jour"] = time.strftime("%Y-%m-%d", time.localtime(t))
        r["sauvegarde_reseau"] = s_; ecrire_reglages(r)
    return resultat

def planificateur():
    """Toutes les 30 s : lance la sauvegarde réseau une fois par jour, à l'heure choisie."""
    while True:
        time.sleep(30)
        try:
            c = conf_sauvegarde()
            if c["actif"] and time.strftime("%H:%M") >= c["heure"] and c.get("dernier_jour") != time.strftime("%Y-%m-%d"):
                faire_sauvegarde_reseau()
        except Exception as e:
            print("Planificateur de sauvegarde :", e, flush=True)

def sauvegarde_publique(c):
    return {k: c[k] for k in ("actif", "chemin", "utilisateur", "domaine", "heure", "jours", "lisible", "complete", "dernier")} | {"mdp_enregistre": bool(c.get("mdp"))}

@app.get("/api/parametres")
def parametres(request: Request):
    u = utilisateur(request, "admin")
    nom, couleur = apparence()
    return {"apparence": {"nom": nom, "couleur": couleur}, "sauvegarde": sauvegarde_publique(conf_sauvegarde()) if u["role"] == "tout" else None,
            "modifiable": u["role"] == "tout"}

@app.put("/api/parametres/sauvegarde")
def parametres_sauvegarde(b: dict, request: Request):
    u = utilisateur(request, "tout")
    with VERROU_REGLAGES:
        r = lire_reglages(); c = valider_sauvegarde(b, {**SAUV_DEFAUT, **r.get("sauvegarde_reseau", {})})
        if c["actif"] and not c["mdp"]: raise HTTPException(400, "Indique le mot de passe du compte")
        r["sauvegarde_reseau"] = c; ecrire_reglages(r)
    audit("parametres_sauvegarde", u["login"], ip_client(request), actif=c["actif"], chemin=c["chemin"])
    return {"ok": True, "sauvegarde": sauvegarde_publique(c)}

@app.post("/api/parametres/sauvegarde/tester")
def parametres_tester(b: dict, request: Request):
    utilisateur(request, "tout")
    c = valider_sauvegarde({**b, "actif": False}, conf_sauvegarde())
    mdp = str(b["mdp"]) if b.get("mdp") else None
    if mdp is None and not c.get("mdp"): raise HTTPException(400, "Indique le mot de passe du compte")
    try:
        with PartageSMB(c, mdp) as p:
            essai = f".test-{secrets.token_hex(4)}.txt"
            p.ecrire(essai, b"Test d'ecriture de la sauvegarde. Ce fichier peut etre supprime.\r\n"); p.supprimer(essai)
    except HTTPException: raise
    except Exception as e:
        return {"ok": False, "message": message_smb(e)}
    return {"ok": True, "message": f"Connexion réussie : écriture possible dans {p.base}"}

@app.post("/api/parametres/sauvegarde/lancer")
def parametres_lancer(request: Request):
    u = utilisateur(request, "tout")
    c = conf_sauvegarde()
    if not c["chemin"] or not c.get("mdp"): raise HTTPException(400, "Enregistre d'abord le chemin, l'identifiant et le mot de passe")
    return faire_sauvegarde_reseau(u["login"])


@app.post("/api/apercu")
def apercu(b: dict, request: Request):
    utilisateur(request, "redacteur")
    return {"html": rendre(str(b.get("md", ""))[:200_000])[0]}


# ----------------------------------------------------------------- panneau Domaines (administrateurs)
COULEUR_OK = re.compile(r"#[0-9a-fA-F]{6}")

def lire_domaine(b, defaut=None):
    nom = re.sub(r"\s+", " ", str(b.get("nom", (defaut or {}).get("nom", "")))).strip()
    desc = re.sub(r"\s+", " ", str(b.get("desc", (defaut or {}).get("desc", "")))).strip()[:160]
    couleur = str(b.get("couleur", (defaut or {}).get("couleur", ""))).strip()
    if not 2 <= len(nom) <= 60: raise HTTPException(400, "Le nom du domaine doit faire entre 2 et 60 caractères")
    if not COULEUR_OK.fullmatch(couleur): raise HTTPException(400, "Couleur invalide (format #rrggbb)")
    acces = str(b.get("acces", (defaut or {}).get("acces", "tous")))
    if acces not in ACCES: raise HTTPException(400, "Accès inconnu")
    return nom, desc, couleur.lower(), acces

def nom_pris(perso, nom, sauf=None):
    return any(c["nom"].lower() == nom.lower() and c["id"] != sauf for c in perso["categories"])

@app.get("/api/domaines")
def domaines_liste(request: Request):
    utilisateur(request, "admin")
    with ETAT.verrou:
        perso = lire_memos(cle())
    nb = lambda cid: sum(1 for m in perso["memos"] if m["cat"] == cid)
    return {"domaines": [dict(c, memos=nb(c["id"]), acces=c.get("acces", "tous")) for c in perso["categories"]], "couleurs": COULEURS}

@app.post("/api/domaines")
def domaine_creer(b: dict, request: Request):
    u = utilisateur(request, "admin")
    with ETAT.verrou:
        perso = lire_memos(cle())
        nom, desc, couleur, acces = lire_domaine(b, {"couleur": COULEURS[len(perso["categories"]) % len(COULEURS)]})
        if nom_pris(perso, nom): raise HTTPException(400, "Un domaine porte déjà ce nom")
        cid = "equipe-" + secrets.token_hex(4)
        perso["categories"].append({"id": cid, "nom": nom, "couleur": couleur, "desc": desc or "Mémos de l'équipe", "acces": acces})
        ecrire_memos(cle(), perso)
    audit("domaine_creation", u["login"], ip_client(request), domaine=nom)
    return {"ok": True, "id": cid}

@app.put("/api/domaines/{cid}")
def domaine_modifier(cid: str, b: dict, request: Request):
    u = utilisateur(request, "admin")
    with ETAT.verrou:
        perso = lire_memos(cle())
        c = next((x for x in perso["categories"] if x["id"] == cid), None)
        if not c: raise HTTPException(404, "Domaine introuvable")
        nom, desc, couleur, acces = lire_domaine(b, c)
        if nom_pris(perso, nom, sauf=cid): raise HTTPException(400, "Un domaine porte déjà ce nom")
        c.update(nom=nom, desc=desc or "Mémos de l'équipe", couleur=couleur, acces=acces)
        ecrire_memos(cle(), perso)
    audit("domaine_modification", u["login"], ip_client(request), domaine=nom)
    return {"ok": True}

@app.delete("/api/domaines/{cid}")
def domaine_supprimer(cid: str, request: Request, avec_memos: bool = False):
    u = utilisateur(request, "admin")
    with ETAT.verrou:
        perso = lire_memos(cle())
        c = next((x for x in perso["categories"] if x["id"] == cid), None)
        if not c: raise HTTPException(404, "Domaine introuvable")
        n = sum(1 for m in perso["memos"] if m["cat"] == cid)
        if n and not avec_memos:
            raise HTTPException(409, f"Ce domaine contient {n} mémo{'s' if n > 1 else ''}")
        perso["memos"] = [m for m in perso["memos"] if m["cat"] != cid]
        perso["categories"] = [x for x in perso["categories"] if x["id"] != cid]
        ecrire_memos(cle(), perso)
    audit("domaine_suppression", u["login"], ip_client(request), domaine=c["nom"], memos_supprimes=n)
    return {"ok": True, "memos_supprimes": n}


# ----------------------------------------------------------------- panneau Utilisateurs (administrateurs)
def compte_public(c):
    return {k: c.get(k) for k in ("login", "nom", "role", "actif", "doit_changer", "cree", "cree_par", "derniere_connexion")}

@app.get("/api/utilisateurs")
def utilisateurs_liste(request: Request):
    utilisateur(request, "admin")
    with VERROU_COMPTES:
        d = lire_comptes()
    return {"longueur_min": max(12, int(CFG["mots_de_passe"]["longueur_min"])),
            "comptes": sorted((compte_public(c) for c in d["comptes"].values()), key=lambda c: c["nom"].lower())}

@app.post("/api/utilisateurs")
def utilisateur_creer(b: dict, request: Request):
    moi = utilisateur(request, "admin")
    login = str(b.get("login", "")).strip()
    nom = re.sub(r"\s+", " ", str(b.get("nom", ""))).strip()[:80]
    role = str(b.get("role", "lecteur"))
    if not LOGIN_OK.fullmatch(login):
        raise HTTPException(400, "Identifiant invalide : 2 à 64 caractères, lettres, chiffres, point, tiret, tiret bas")
    if login.lower() == CFG["admin_principal"]["identifiant"].lower():
        raise HTTPException(400, "Cet identifiant est réservé au compte administrateur principal")
    if len(nom) < 2:
        raise HTTPException(400, "Indique le nom complet")
    if role not in ROLES:
        raise HTTPException(400, "Rôle inconnu")
    if not peut_gerer(moi, role):
        raise HTTPException(403, "Seul un compte « Tout » peut créer un administrateur")
    mdp = mdp_temporaire(); sel = os.urandom(16)
    with VERROU_COMPTES:
        d = lire_comptes()
        if login.lower() in d["comptes"]:
            raise HTTPException(400, "Ce compte existe déjà")
        d["comptes"][login.lower()] = {"login": login, "nom": nom, "role": role, "actif": True, "doit_changer": True,
                                       "sel": b64(sel), "hash": b64(hacher(mdp, sel)), "cree": int(time.time()),
                                       "cree_par": moi["login"], "derniere_connexion": None}
        ecrire_comptes(d)
    audit("utilisateur_creation", moi["login"], ip_client(request), cible=login, role=role)
    return {"ok": True, "login": login, "mot_de_passe_temporaire": mdp}

def _modifier(request, login, action):
    moi = utilisateur(request, "admin")
    with VERROU_COMPTES:
        d = lire_comptes(); c = d["comptes"].get(login.lower())
        if not c:
            raise HTTPException(404, "Compte introuvable")
        soi = moi["source"] == "compte" and moi["login"].lower() == login.lower()
        if not soi and not peut_gerer(moi, c["role"]):
            raise HTTPException(403, "Seul un compte « Tout » peut modifier un administrateur")
        detail = action(d, c, soi, moi)
        ecrire_comptes(d)
    return moi, c, detail

@app.put("/api/utilisateurs/{login}")
def utilisateur_modifier(login: str, b: dict, request: Request):
    def action(d, c, soi, moi):
        if "nom" in b:
            nom = re.sub(r"\s+", " ", str(b["nom"])).strip()[:80]
            if len(nom) < 2: raise HTTPException(400, "Indique le nom complet")
            c["nom"] = nom
        if "role" in b:
            if b["role"] not in ROLES: raise HTTPException(400, "Rôle inconnu")
            if soi and b["role"] != c["role"]: raise HTTPException(400, "Tu ne peux pas changer ton propre rôle")
            if not peut_gerer(moi, b["role"]): raise HTTPException(403, "Seul un compte « Tout » peut donner ce rôle")
            c["role"] = b["role"]
        if "actif" in b:
            if soi and not b["actif"]: raise HTTPException(400, "Tu ne peux pas désactiver ton propre compte")
            c["actif"] = bool(b["actif"])
        return {k: b[k] for k in ("role", "actif", "nom") if k in b}
    moi, c, detail = _modifier(request, login, action)
    fermer_sessions(c["login"])           # le nouveau rôle ou la désactivation s'applique tout de suite
    audit("utilisateur_modification", moi["login"], ip_client(request), cible=c["login"], **{k: v for k, v in detail.items() if k != "nom"})
    return {"ok": True, "compte": compte_public(c)}

@app.post("/api/utilisateurs/{login}/reinitialiser")
def utilisateur_reinitialiser(login: str, request: Request):
    mdp = mdp_temporaire()
    def action(d, c, soi, moi):
        sel = os.urandom(16); c.update(sel=b64(sel), hash=b64(hacher(mdp, sel)), doit_changer=True)
    moi, c, _ = _modifier(request, login, action)
    fermer_sessions(c["login"])
    audit("utilisateur_reinitialisation", moi["login"], ip_client(request), cible=c["login"])
    return {"ok": True, "login": c["login"], "mot_de_passe_temporaire": mdp}

@app.delete("/api/utilisateurs/{login}")
def utilisateur_supprimer(login: str, request: Request):
    moi = utilisateur(request, "admin")
    if moi["source"] == "compte" and moi["login"].lower() == login.lower():
        raise HTTPException(400, "Tu ne peux pas supprimer ton propre compte")
    with VERROU_COMPTES:
        d = lire_comptes(); c = d["comptes"].get(login.lower())
        if not c: raise HTTPException(404, "Compte introuvable")
        if not peut_gerer(moi, c["role"]): raise HTTPException(403, "Seul un compte « Tout » peut supprimer un administrateur")
        del d["comptes"][login.lower()]
        ecrire_comptes(d)
    fermer_sessions(c["login"])
    audit("utilisateur_suppression", moi["login"], ip_client(request), cible=c["login"])
    return {"ok": True}

@app.post("/api/motdepasse")
def changer_mon_mdp(b: dict, request: Request):
    u = utilisateur(request, changement_ok=True)
    if u["source"] != "compte":
        raise HTTPException(400, "Le mot de passe du compte administrateur principal se change sur le serveur (commande --admin-mdp)")
    ancien, nouveau = str(b.get("ancien", "")), str(b.get("nouveau", ""))
    if not verifier_local(u["login"], ancien):
        raise HTTPException(401, "Mot de passe actuel incorrect")
    if nouveau == ancien:
        raise HTTPException(400, "Choisis un mot de passe différent du précédent")
    regle_mdp(nouveau)
    sel = os.urandom(16)
    with VERROU_COMPTES:
        d = lire_comptes(); c = d["comptes"][u["login"].lower()]
        c.update(sel=b64(sel), hash=b64(hacher(nouveau, sel)), doit_changer=False)
        ecrire_comptes(d)
    jeton = request.cookies.get(COOKIE, "")
    fermer_sessions(u["login"], sauf=jeton)     # les autres sessions de ce compte sont fermées
    with ETAT.verrou:
        if jeton in ETAT.sessions: ETAT.sessions[jeton]["u"]["doit_changer"] = False
    audit("mot_de_passe_change", u["login"], ip_client(request))
    return {"ok": True}


@app.get("/api/journal")
def journal(request: Request):
    utilisateur(request, "admin")
    if not AUDIT.exists(): return {"lignes": []}
    with open(AUDIT, "rb") as f:
        f.seek(0, 2); taille = f.tell(); f.seek(max(0, taille - 400_000))
        lignes = f.read().decode("utf-8", "replace").splitlines()[-300:]
    out = []
    for l in reversed(lignes):
        try: out.append(json.loads(l))
        except ValueError: pass
    return {"lignes": out}


def main():
    a = sys.argv[1:]
    if "--initialiser" in a:
        DATA.mkdir(parents=True, exist_ok=True)
        fc = Path(os.environ.get("CODEX_FICHIER_CLE", CFG["fichier_cle"]))
        if not fc.exists():
            fc.parent.mkdir(parents=True, exist_ok=True); ecrire(fc, b64(os.urandom(32)) + "\n", 0o640); print("Clé de données créée :", fc)
        if os.environ.get("CODEX_ADMIN_MDP") and not ADMIN.exists():
            definir_admin(os.environ["CODEX_ADMIN_MDP"]); print("Compte administrateur créé :", CFG["admin_principal"]["identifiant"])
    elif "--admin-mdp" in a:
        definir_admin(os.environ.get("CODEX_ADMIN_MDP", "")); print("Mot de passe du compte administrateur changé.")
    else:
        import uvicorn
        threading.Thread(target=planificateur, daemon=True, name="sauvegarde").start()
        uvicorn.run(app, host=CFG["hote"], port=int(CFG["port"]), proxy_headers=False, server_header=False, log_level="warning")


if __name__ == "__main__":
    main()
