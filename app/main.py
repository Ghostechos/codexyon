#!/usr/bin/env python3
"""
Codexyon — documentation technique d'équipe, avec ses propres comptes utilisateurs.

  python main.py                  lance le serveur
  python main.py --initialiser    crée la clé de données et le compte administrateur principal (mot de passe : CODEX_ADMIN_MDP)
  python main.py --admin-mdp      change le mot de passe du compte administrateur principal (CODEX_ADMIN_MDP)

Configuration : fichier JSON (CODEX_CONFIG, défaut /etc/codexyon/config.json), voir config.example.json.
"""
import base64, html, ipaddress, json, os, re, secrets, sys, threading, time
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
ROLES = ("lecteur", "redacteur", "admin")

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
        return {"login": ident, "nom": "Administrateur principal", "role": "admin", "source": "principal"}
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

# ----------------------------------------------------------------- rendu markdown (HTML brut désactivé)
def rendre(md_txt: str):
    md = markdown.Markdown(extensions=["tables", "fenced_code", "sane_lists"], output_format="html")
    md.preprocessors.deregister("html_block")
    md.inlinePatterns.deregister("html")
    sortie = md.convert(md_txt.replace("\\|", "|"))
    sortie = re.sub(r'href="\s*(javascript|data|vbscript):[^"]*"', 'href="#"', sortie, flags=re.I)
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
            fw = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
            if fw:
                ipaddress.ip_address(fw); return fw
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
        "Cache-Control": "public, max-age=31536000, immutable" if p.startswith(("/fonts/", "/icones/")) else "no-store",
        "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; font-src 'self'; img-src 'self' data:; connect-src 'self'; manifest-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
    })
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


PAGE = None
@app.get("/", response_class=HTMLResponse)
def page():
    global PAGE
    if PAGE is None:
        nom = html.escape(CFG["nom"])
        PAGE = ((APPDIR / "static" / "index.html").read_text(encoding="utf-8")
                .replace("__NOM_APPLI__", nom).replace("__INITIALE__", html.escape(CFG["nom"][0].upper()))
                .replace("--accent:#7ea6ff", "--accent:" + CFG["couleur"]).replace("--accent:#3c63d6", "--accent:" + CFG["couleur"]))
    return PAGE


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
    return JSONResponse({"name": CFG["nom"], "short_name": CFG["nom"][:12], "start_url": "/", "scope": "/", "display": "standalone",
                         "background_color": "#0d1117", "theme_color": "#0d1117", "lang": "fr",
                         "icons": [{"src": f"/icones/icone-{t}.png", "sizes": f"{t}x{t}", "type": "image/png", "purpose": "any maskable"}
                                   for t in (192, 512)]}, media_type="application/manifest+json")


@app.get("/api/session")
def session(request: Request):
    try:
        u = utilisateur(request, changement_ok=True)
        return {"connecte": True, "utilisateur": u, "nom_appli": CFG["nom"]}
    except HTTPException:
        return {"connecte": False, "nom_appli": CFG["nom"]}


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


def memo_public(m):
    k = (m["id"], m["modifie"])
    if k not in ETAT.rendu:
        if len(ETAT.rendu) > 2000: ETAT.rendu.clear()
        ETAT.rendu[k] = rendre(m["md"])
    h, sections, plein = ETAT.rendu[k]
    return {**{x: m.get(x) for x in ("id", "cat", "titre", "resume", "tags", "cree", "modifie", "auteur", "auteur_nom", "modifie_par")},
            "md": m["md"], "html": h, "sections": sections, "plein": plein, "perso": True, "demo": bool(m.get("demo"))}


@app.get("/api/donnees")
def donnees(request: Request):
    utilisateur(request)
    with ETAT.verrou:
        perso = lire_memos(cle())
    ids = {m["id"] for m in perso["memos"]}
    return {"categories": [dict(c, perso=True) for c in perso["categories"]],
            "fiches": [memo_public(m) for m in perso["memos"]],
            # glossaire : un terme dont la fiche a été supprimée reste, sans le lien
            "glossaire": [g if not g.get("f") or g["f"] in ids else dict(g, f="") for g in base()["glossaire"]]}


COULEURS = ["#8fd3ff", "#ffb86b", "#9ef0b0", "#ff9ecf", "#c7b3ff", "#f5e07a", "#7ee0d0", "#ffa3a3"]

def valider(b, perso):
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
    if cat not in {c["id"] for c in perso["categories"]}: raise HTTPException(400, "Choisis un domaine")
    tags = [t.strip()[:40] for t in str(b.get("tags", "")).split(",") if t.strip()][:12]
    return {"titre": titre, "cat": cat, "resume": str(b.get("resume", "")).strip()[:300], "tags": tags, "md": md_txt}

def nettoyer_categories(perso):
    """Les domaines de l'équipe restent, même vides : on les supprime dans le menu Domaines."""


@app.post("/api/memos")
def memo_creer(b: dict, request: Request):
    u = utilisateur(request, "redacteur")
    with ETAT.verrou:
        perso = lire_memos(cle())
        m = valider(b, perso)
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
        m = next((x for x in perso["memos"] if x["id"] == mid), None)
        if not m: raise HTTPException(404, "Mémo introuvable")
        m.update(valider(b, perso), modifie=int(time.time()), modifie_par=u["nom"])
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
        m = next((x for x in perso["memos"] if x["id"] == mid), None)
        if not m: raise HTTPException(404, "Mémo introuvable")
        if u["role"] != "admin" and m.get("auteur") != u["login"]:
            raise HTTPException(403, "Seul son auteur ou un administrateur peut supprimer ce mémo")
        perso["memos"] = [x for x in perso["memos"] if x["id"] != mid]
        nettoyer_categories(perso)
        ecrire_memos(cle(), perso)
    audit("memo_suppression", u["login"], ip_client(request), memo=mid)
    return {"ok": True}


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
    return nom, desc, couleur.lower()

def nom_pris(perso, nom, sauf=None):
    return any(c["nom"].lower() == nom.lower() and c["id"] != sauf for c in perso["categories"])

@app.get("/api/domaines")
def domaines_liste(request: Request):
    utilisateur(request, "admin")
    with ETAT.verrou:
        perso = lire_memos(cle())
    nb = lambda cid: sum(1 for m in perso["memos"] if m["cat"] == cid)
    return {"domaines": [dict(c, memos=nb(c["id"])) for c in perso["categories"]], "couleurs": COULEURS}

@app.post("/api/domaines")
def domaine_creer(b: dict, request: Request):
    u = utilisateur(request, "admin")
    with ETAT.verrou:
        perso = lire_memos(cle())
        nom, desc, couleur = lire_domaine(b, {"couleur": COULEURS[len(perso["categories"]) % len(COULEURS)]})
        if nom_pris(perso, nom): raise HTTPException(400, "Un domaine porte déjà ce nom")
        cid = "equipe-" + secrets.token_hex(4)
        perso["categories"].append({"id": cid, "nom": nom, "couleur": couleur, "desc": desc or "Mémos de l'équipe"})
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
        nom, desc, couleur = lire_domaine(b, c)
        if nom_pris(perso, nom, sauf=cid): raise HTTPException(400, "Un domaine porte déjà ce nom")
        c.update(nom=nom, desc=desc or "Mémos de l'équipe", couleur=couleur)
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
        detail = action(d, c, soi)
        ecrire_comptes(d)
    return moi, c, detail

@app.put("/api/utilisateurs/{login}")
def utilisateur_modifier(login: str, b: dict, request: Request):
    def action(d, c, soi):
        if "nom" in b:
            nom = re.sub(r"\s+", " ", str(b["nom"])).strip()[:80]
            if len(nom) < 2: raise HTTPException(400, "Indique le nom complet")
            c["nom"] = nom
        if "role" in b:
            if b["role"] not in ROLES: raise HTTPException(400, "Rôle inconnu")
            if soi and b["role"] != "admin": raise HTTPException(400, "Tu ne peux pas retirer ton propre rôle d'administrateur")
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
    def action(d, c, soi):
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
        d = lire_comptes(); c = d["comptes"].pop(login.lower(), None)
        if not c: raise HTTPException(404, "Compte introuvable")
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
        uvicorn.run(app, host=CFG["hote"], port=int(CFG["port"]), proxy_headers=False, server_header=False, log_level="warning")


if __name__ == "__main__":
    main()
