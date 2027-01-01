"""Tests de bout en bout : compte administrateur principal, comptes créés dans le panneau Utilisateurs,
rôles, mémos chiffrés, journal.  Lancer :  python -m pytest -q tests/"""
import json, sys, importlib
from pathlib import Path
import pytest

RACINE = Path(__file__).resolve().parent.parent
ADMIN_MDP = "AdminSolide2026!"


@pytest.fixture()
def appli(tmp_path, monkeypatch):
    cfg = {"nom": "DocIT Acme", "couleur": "#ff8800", "donnees": str(tmp_path / "data"), "fichier_cle": str(tmp_path / "cle")}
    (tmp_path / "config.json").write_text(json.dumps(cfg))
    monkeypatch.setenv("CODEX_CONFIG", str(tmp_path / "config.json"))
    monkeypatch.setenv("CODEX_ADMIN_MDP", ADMIN_MDP)
    sys.path.insert(0, str(RACINE / "app"))
    if "main" in sys.modules: del sys.modules["main"]
    main = importlib.import_module("main")
    monkeypatch.setattr(sys, "argv", ["main.py", "--initialiser"]); main.main()
    from fastapi.testclient import TestClient
    client = TestClient(main.app, client=("192.168.10.25", 50000))
    client.headers.update({"X-Codex": "1"})
    yield main, client
    sys.path.remove(str(RACINE / "app"))


def connecter(client, login, mdp):
    return client.post("/api/connexion", json={"identifiant": login, "mdp": mdp})


def admin(c):
    assert connecter(c, "admin", ADMIN_MDP).status_code == 200


def creer(c, login, nom, role, mdp):
    """L'admin crée le compte, la personne se connecte et choisit son mot de passe. Laisse l'admin connecté."""
    admin(c)
    tmp = c.post("/api/utilisateurs", json={"nom": nom, "login": login, "role": role}).json()["mot_de_passe_temporaire"]
    c.post("/api/deconnexion")
    connecter(c, login, tmp)
    assert c.post("/api/motdepasse", json={"ancien": tmp, "nouveau": mdp}).status_code == 200
    c.post("/api/deconnexion")


@pytest.fixture()
def equipe(appli):
    main, c = appli
    creer(c, "bmartin", "Bruno Martin", "redacteur", "Bruno a un bon mot de passe")
    creer(c, "cleroy", "Chloé Leroy", "lecteur", "Chloe a un bon mot de passe")
    return main, c


def test_nom_et_couleur_personnalises(appli):
    _, c = appli
    page = c.get("/").text
    assert "<title>DocIT Acme</title>" in page and "__NOM_APPLI__" not in page and "--accent:#ff8800" in page
    assert c.get("/manifest.webmanifest").json()["name"] == "DocIT Acme"
    assert "Active Directory" not in page


def test_compte_administrateur_principal(appli):
    _, c = appli
    r = connecter(c, "admin", ADMIN_MDP)
    assert r.status_code == 200 and r.json()["utilisateur"]["role"] == "tout"          # le compte principal a le rôle « Tout »
    r = c.post("/api/motdepasse", json={"ancien": ADMIN_MDP, "nouveau": "Autre mot de passe long"})
    assert r.status_code == 400 and "--admin-mdp" in r.json()["detail"]


def test_refus(equipe):
    _, c = equipe
    assert connecter(c, "bmartin", "mauvais").status_code == 401
    assert connecter(c, "bmartin", "").status_code == 401
    assert connecter(c, "admin", "").status_code == 401
    assert connecter(c, "inconnu", "x").status_code == 401
    assert connecter(c, "*)(objectClass=*", "x").status_code == 401


def test_limite_d_essais(equipe):
    _, c = equipe
    for _ in range(5): connecter(c, "bmartin", "faux")
    assert connecter(c, "bmartin", "Bruno a un bon mot de passe").status_code == 429


def test_permissions_et_auteur(equipe):
    main, c = equipe
    assert c.get("/api/donnees").status_code == 401
    connecter(c, "bmartin", "Bruno a un bon mot de passe")
    r = c.post("/api/memos", json={"titre": "Procédure VPN", "nouvelle_cat": "Réseau interne", "md": "## Commandes\n\n```\nshow vpn\n```"})
    assert r.status_code == 200; mid = r.json()["id"]
    memo = next(f for f in c.get("/api/donnees").json()["fiches"] if f["id"] == mid)
    assert memo["auteur"] == "bmartin" and memo["auteur_nom"] == "Bruno Martin"
    c.post("/api/deconnexion")
    connecter(c, "cleroy", "Chloe a un bon mot de passe")       # lecteur : lit, n'écrit pas
    assert any(f["id"] == mid for f in c.get("/api/donnees").json()["fiches"])
    assert c.post("/api/memos", json={"titre": "Essai", "cat": "linux", "md": "x"}).status_code == 403
    assert c.delete(f"/api/memos/{mid}").status_code == 403
    assert c.get("/api/journal").status_code == 403
    c.post("/api/deconnexion")
    admin(c)                                                     # admin : journal + suppression
    actions = [l["action"] for l in c.get("/api/journal").json()["lignes"]]
    assert "memo_creation" in actions and "connexion" in actions
    assert c.delete(f"/api/memos/{mid}").status_code == 200


def test_chiffrement_sur_disque(equipe):
    main, c = equipe
    connecter(c, "bmartin", "Bruno a un bon mot de passe")
    c.post("/api/memos", json={"titre": "Mot secret ZORGLUB", "cat": "linux", "md": "contenu ZORGLUB"})
    disque = (Path(main.DATA) / "memos.enc").read_bytes()
    assert b"ZORGLUB" not in disque


def test_reseau_non_autorise(appli):
    main, _ = appli
    from fastapi.testclient import TestClient
    assert TestClient(main.app, client=("8.8.8.8", 1)).get("/").status_code == 403


# ------------------------------------------------------------------ panneau Utilisateurs
def test_creer_un_compte_et_premiere_connexion(appli):
    main, c = appli
    admin(c)
    r = c.post("/api/utilisateurs", json={"nom": "Paul Presta", "login": "paul.presta", "role": "redacteur"})
    assert r.status_code == 200, r.text
    tmp = r.json()["mot_de_passe_temporaire"]
    assert len(tmp) == 17                                                  # 3 groupes de 5, séparés par des tirets
    assert "hash" not in json.dumps(c.get("/api/utilisateurs").json())
    c.post("/api/deconnexion")
    r = connecter(c, "paul.presta", tmp)
    assert r.status_code == 200 and r.json()["utilisateur"]["doit_changer"] is True
    assert c.get("/api/donnees").status_code == 428                       # bloqué tant que le mot de passe n'est pas changé
    assert c.post("/api/motdepasse", json={"ancien": tmp, "nouveau": "court"}).status_code == 400
    assert c.post("/api/motdepasse", json={"ancien": tmp, "nouveau": "Une phrase de passe solide"}).status_code == 200
    assert c.get("/api/donnees").status_code == 200
    assert c.post("/api/memos", json={"titre": "Note presta", "cat": "linux", "md": "x"}).status_code == 200   # rédacteur
    assert c.get("/api/utilisateurs").status_code == 403                    # pas admin
    c.post("/api/deconnexion")
    assert connecter(c, "paul.presta", tmp).status_code == 401              # l'ancien ne marche plus
    assert connecter(c, "paul.presta", "Une phrase de passe solide").status_code == 200


def test_desactiver_reinitialiser_supprimer(appli):
    main, c = appli
    admin(c)
    tmp = c.post("/api/utilisateurs", json={"nom": "Léa Test", "login": "lea", "role": "lecteur"}).json()["mot_de_passe_temporaire"]
    # une deuxième session (Léa) pour vérifier qu'elle est coupée
    from fastapi.testclient import TestClient
    lea = TestClient(main.app, client=("192.168.10.30", 1)); lea.headers.update({"X-Codex": "1"})
    lea.post("/api/connexion", json={"identifiant": "lea", "mdp": tmp})
    lea.post("/api/motdepasse", json={"ancien": tmp, "nouveau": "Lea a un bon mot de passe"})
    assert lea.get("/api/donnees").status_code == 200
    assert c.put("/api/utilisateurs/lea", json={"actif": False}).status_code == 200
    assert lea.get("/api/donnees").status_code == 401                         # session coupée tout de suite
    assert lea.post("/api/connexion", json={"identifiant": "lea", "mdp": "Lea a un bon mot de passe"}).status_code == 401
    c.put("/api/utilisateurs/lea", json={"actif": True})
    nouveau = c.post("/api/utilisateurs/lea/reinitialiser").json()["mot_de_passe_temporaire"]
    assert lea.post("/api/connexion", json={"identifiant": "lea", "mdp": "Lea a un bon mot de passe"}).status_code == 401
    assert lea.post("/api/connexion", json={"identifiant": "lea", "mdp": nouveau}).json()["utilisateur"]["doit_changer"]
    assert c.put("/api/utilisateurs/lea", json={"role": "admin"}).status_code == 200
    assert c.delete("/api/utilisateurs/lea").status_code == 200
    assert lea.post("/api/connexion", json={"identifiant": "lea", "mdp": nouveau}).status_code == 401
    actions = [l["action"] for l in c.get("/api/journal").json()["lignes"]]
    for a in ("utilisateur_creation", "utilisateur_modification", "utilisateur_reinitialisation", "utilisateur_suppression", "mot_de_passe_change"):
        assert a in actions, a


def test_garde_fous(appli):
    main, c = appli
    admin(c)
    assert c.post("/api/utilisateurs", json={"nom": "X", "login": "admin", "role": "admin"}).status_code == 400     # réservé
    assert c.post("/api/utilisateurs", json={"nom": "Bad", "login": "a b", "role": "lecteur"}).status_code == 400        # identifiant invalide
    assert c.post("/api/utilisateurs", json={"nom": "Bad", "login": "ok", "role": "root"}).status_code == 400            # rôle inconnu
    tmp = c.post("/api/utilisateurs", json={"nom": "Admin Deux", "login": "admin2", "role": "admin"}).json()["mot_de_passe_temporaire"]
    assert c.post("/api/utilisateurs", json={"nom": "Doublon", "login": "ADMIN2", "role": "lecteur"}).status_code == 400  # doublon (casse ignorée)
    c.post("/api/deconnexion")
    connecter(c, "admin2", tmp); c.post("/api/motdepasse", json={"ancien": tmp, "nouveau": "Deuxieme admin solide"})
    assert c.put("/api/utilisateurs/admin2", json={"role": "lecteur"}).status_code == 400    # ne peut pas se rétrograder
    assert c.put("/api/utilisateurs/admin2", json={"actif": False}).status_code == 400       # ni se désactiver
    assert c.delete("/api/utilisateurs/admin2").status_code == 400                           # ni se supprimer
    assert c.post("/api/motdepasse", json={"ancien": "faux", "nouveau": "Nouveau mot de passe ok"}).status_code == 401
    disque = (Path(main.DATA) / "utilisateurs.json").read_text()
    assert "Deuxieme admin solide" not in disque and tmp not in disque                       # seulement des empreintes


# ------------------------------------------------------------------ panneau Domaines et contenu de démonstration
def test_demo_installee_une_fois_et_modifiable(equipe):
    main, c = equipe
    admin(c)
    d = c.get("/api/donnees").json()
    cats = {x["id"]: x for x in d["categories"]}
    assert {"methodo", "linux", "reseau", "secu"} <= set(cats)                             # domaines d'exemple installés
    demo = [f for f in d["fiches"] if f.get("demo")]
    assert len(demo) == 6 and all(f["perso"] for f in demo)                                # fiches d'exemple = mémos ordinaires
    assert "<table>" in next(f for f in demo if f["id"] == "bienvenue")["html"]
    # l'admin modifie un domaine d'exemple (nom, couleur) et une fiche d'exemple
    assert c.put("/api/domaines/linux", json={"nom": "Serveurs Linux", "desc": "Debian et Ubuntu", "couleur": "#123456"}).status_code == 200
    assert c.put("/api/memos/linux-services", json={"titre": "Services systemd", "cat": "linux", "md": "## Commandes\n\n```\nsystemctl status\n```"}).status_code == 200
    d = c.get("/api/donnees").json()
    assert {x["id"]: x for x in d["categories"]}["linux"]["nom"] == "Serveurs Linux"
    f = next(x for x in d["fiches"] if x["id"] == "linux-services")
    assert f["titre"] == "Services systemd" and not f["demo"]
    # suppression d'une fiche d'exemple : réservée à l'admin, et elle ne revient pas
    c.post("/api/deconnexion"); connecter(c, "bmartin", "Bruno a un bon mot de passe")
    assert c.delete("/api/memos/reseau-diagnostic").status_code == 403
    c.post("/api/deconnexion"); admin(c)
    assert c.delete("/api/memos/reseau-diagnostic").status_code == 200
    main.ETAT.base = None
    d = c.get("/api/donnees").json()
    assert not any(x["id"] == "reseau-diagnostic" for x in d["fiches"])
    assert all(g.get("f") != "reseau-diagnostic" for g in d["glossaire"])                   # lien du glossaire retiré


def test_creer_modifier_supprimer_un_domaine(equipe):
    main, c = equipe
    connecter(c, "bmartin", "Bruno a un bon mot de passe")
    assert c.get("/api/domaines").status_code == 403                                     # réservé aux administrateurs
    assert c.post("/api/domaines", json={"nom": "X", "couleur": "#112233"}).status_code == 403
    assert c.delete("/api/domaines/linux?avec_memos=true").status_code == 403
    c.post("/api/deconnexion"); admin(c)
    r = c.post("/api/domaines", json={"nom": "Sauvegardes", "desc": "Veeam et restic", "couleur": "#AA33CC"})
    assert r.status_code == 200, r.text; did = r.json()["id"]
    assert c.post("/api/domaines", json={"nom": "sauvegardes", "couleur": "#112233"}).status_code == 400   # nom déjà pris
    assert c.post("/api/domaines", json={"nom": "Linux", "couleur": "#112233"}).status_code == 400         # pris par un exemple
    assert c.post("/api/domaines", json={"nom": "Ok", "couleur": "rouge"}).status_code == 400              # couleur invalide
    cats = {x["id"]: x for x in c.get("/api/donnees").json()["categories"]}
    assert cats[did]["nom"] == "Sauvegardes" and cats[did]["couleur"] == "#aa33cc"                         # visible même vide
    assert c.put(f"/api/domaines/{did}", json={"nom": "Sauvegarde & PRA", "desc": "", "couleur": "#00ff00"}).status_code == 200
    mid = c.post("/api/memos", json={"titre": "Restaurer un fichier", "cat": did, "md": "x"}).json()["id"]
    c.delete(f"/api/memos/{mid}")
    assert did in {x["id"] for x in c.get("/api/donnees").json()["categories"]}           # reste après le dernier mémo
    assert c.delete(f"/api/domaines/{did}").status_code == 200
    # domaine d'exemple avec ses fiches : confirmation obligatoire, puis tout part
    assert c.delete("/api/domaines/secu").status_code == 409
    r = c.delete("/api/domaines/secu?avec_memos=true")
    assert r.status_code == 200 and r.json()["memos_supprimes"] == 1
    d = c.get("/api/donnees").json()
    assert "secu" not in {x["id"] for x in d["categories"]} and not any(f["cat"] == "secu" for f in d["fiches"])
    actions = [l["action"] for l in c.get("/api/journal").json()["lignes"]]
    for a in ("domaine_creation", "domaine_modification", "domaine_suppression"): assert a in actions, a


def test_ancienne_installation_reparee(appli):
    main, c = appli
    k = main.cle()
    main.ecrire_memos(k, {"memos": [{"id": "memo-ancien", "cat": "windows", "titre": "Ancien mémo", "resume": "", "tags": [], "md": "x",
                                     "cree": 1, "modifie": 1, "auteur": "admin", "auteur_nom": "Admin", "modifie_par": "Admin"}],
                          "categories": [], "masques": ["reseau"]})
    admin(c)
    d = c.get("/api/donnees").json()
    cats = {x["id"] for x in d["categories"]}
    assert "windows" in cats and "linux" in cats                                            # domaine recréé + démo ajoutée
    assert any(f["id"] == "memo-ancien" for f in d["fiches"])


# ------------------------------------------------------------------ images, historique, accès, export / import
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64

def test_images_dans_les_memos(equipe):
    main, c = equipe
    connecter(c, "cleroy", "Chloe a un bon mot de passe")
    assert c.post("/api/images", content=PNG, headers={"Content-Type": "image/png"}).status_code == 403    # lecteur
    c.post("/api/deconnexion"); connecter(c, "bmartin", "Bruno a un bon mot de passe")
    assert c.post("/api/images", content=b"<svg onload=alert(1)>", headers={"Content-Type": "image/svg+xml"}).status_code == 415
    assert c.post("/api/images", content=b"pas une image", headers={"Content-Type": "image/png"}).status_code == 415
    assert c.post("/api/images", content=b"\x89PNG\r\n\x1a\n" + b"0" * (5 * 1024 * 1024), headers={"Content-Type": "image/png"}).status_code == 413
    r = c.post("/api/images", content=PNG, headers={"Content-Type": "image/png"})
    assert r.status_code == 200; url = r.json()["url"]
    iid = url.rsplit("/", 1)[1]
    assert PNG not in (Path(main.DATA) / "images" / f"{iid}.enc").read_bytes()                       # chiffrée sur le disque
    g = c.get(url); assert g.status_code == 200 and g.content == PNG and g.headers["content-type"] == "image/png"
    md = f"![capture]({url})\n\n![pistage](https://exemple.com/x.png)\n\n![](javascript:alert(1))"
    mid = c.post("/api/memos", json={"titre": "Avec image", "cat": "linux", "md": md}).json()["id"]
    h = next(f for f in c.get("/api/donnees").json()["fiches"] if f["id"] == mid)["html"]
    assert f'src="{url}"' in h and "exemple.com" not in h and "javascript" not in h and 'loading="lazy"' in h
    c.post("/api/deconnexion")
    assert c.get(url).status_code == 401                                                              # connexion requise
    assert c.get("/api/images/..%2F..%2Fadmin").status_code in (401, 404)


def test_historique_et_restauration(equipe):
    main, c = equipe
    connecter(c, "bmartin", "Bruno a un bon mot de passe")
    mid = c.post("/api/memos", json={"titre": "Version 1", "cat": "linux", "md": "texte un"}).json()["id"]
    for i in range(2, 24):
        assert c.put(f"/api/memos/{mid}", json={"titre": f"Version {i}", "cat": "linux", "md": f"texte {i}"}).status_code == 200
    r = c.get(f"/api/memos/{mid}/historique").json()
    assert len(r["versions"]) == 20 and r["versions"][0]["titre"] == "Version 22"                    # 20 dernières, la plus récente d'abord
    assert next(f for f in c.get("/api/donnees").json()["fiches"] if f["id"] == mid)["versions"] == 20
    n = next(v["n"] for v in r["versions"] if v["titre"] == "Version 10")
    assert c.post(f"/api/memos/{mid}/restaurer", json={"version": n}).status_code == 200
    f = next(f for f in c.get("/api/donnees").json()["fiches"] if f["id"] == mid)
    assert f["titre"] == "Version 10" and "texte 10" in f["md"]
    assert c.get(f"/api/memos/{mid}/historique").json()["versions"][0]["titre"] == "Version 23"      # l'actuelle a été gardée
    assert c.post(f"/api/memos/{mid}/restaurer", json={"version": 99}).status_code == 404
    c.post("/api/deconnexion"); connecter(c, "cleroy", "Chloe a un bon mot de passe")
    assert c.get(f"/api/memos/{mid}/historique").status_code == 403                                  # lecteur
    actions = [l["action"] for l in (c.post("/api/deconnexion"), admin(c), c.get("/api/journal").json())[2]["lignes"]]
    assert "memo_restauration" in actions


def test_domaines_a_acces_restreint(equipe):
    main, c = equipe
    admin(c)
    rid = c.post("/api/domaines", json={"nom": "Rédaction", "couleur": "#112233", "acces": "redacteurs"}).json()["id"]
    aid = c.post("/api/domaines", json={"nom": "Secrets admin", "couleur": "#112233", "acces": "admins"}).json()["id"]
    assert c.post("/api/domaines", json={"nom": "Bizarre", "couleur": "#112233", "acces": "tout"}).status_code == 400
    m_r = c.post("/api/memos", json={"titre": "Pour les rédacteurs", "cat": rid, "md": "x"}).json()["id"]
    m_a = c.post("/api/memos", json={"titre": "Pour les admins", "cat": aid, "md": "x"}).json()["id"]
    c.post("/api/deconnexion")
    connecter(c, "cleroy", "Chloe a un bon mot de passe")                                              # lecteur
    d = c.get("/api/donnees").json(); cats = {x["id"] for x in d["categories"]}; ids = {f["id"] for f in d["fiches"]}
    assert rid not in cats and aid not in cats and m_r not in ids and m_a not in ids
    c.post("/api/deconnexion"); connecter(c, "bmartin", "Bruno a un bon mot de passe")                # rédacteur
    d = c.get("/api/donnees").json(); cats = {x["id"] for x in d["categories"]}; ids = {f["id"] for f in d["fiches"]}
    assert rid in cats and aid not in cats and m_r in ids and m_a not in ids
    assert c.put(f"/api/memos/{m_a}", json={"titre": "Piratage", "cat": aid, "md": "x"}).status_code == 404
    assert c.get(f"/api/memos/{m_a}/historique").status_code == 404
    assert c.post("/api/memos", json={"titre": "Essai", "cat": aid, "md": "x"}).status_code == 400
    assert c.put(f"/api/memos/{m_r}", json={"titre": "Déplacé", "cat": aid, "md": "x"}).status_code == 400   # pas vers un domaine invisible
    c.post("/api/deconnexion"); admin(c)
    assert c.put(f"/api/domaines/{rid}", json={"nom": "Rédaction", "couleur": "#112233", "acces": "tous"}).status_code == 200
    assert {x["id"]: x for x in c.get("/api/domaines").json()["domaines"]}[rid]["acces"] == "tous"


def test_export_et_import(equipe):
    import io, zipfile
    main, c = equipe
    connecter(c, "bmartin", "Bruno a un bon mot de passe")
    assert c.get("/api/export").status_code == 403                                                     # réservé aux admins
    fichiers = [{"nom": "procedure-vpn.md", "contenu": "# Connexion VPN\r\n\r\n## Commandes\r\n\r\n```\r\nvpn up\r\n```\r\n"},
                {"nom": "Notes réseau.md", "contenu": "Pas de titre dans ce fichier."}]
    r = c.post("/api/import", json={"cat": "reseau", "fichiers": fichiers})
    assert r.status_code == 200 and len(r.json()["crees"]) == 2
    d = {f["titre"]: f for f in c.get("/api/donnees").json()["fiches"]}
    assert "Connexion VPN" in d and "Notes réseau" in d and "\r" not in d["Connexion VPN"]["md"]
    assert d["Connexion VPN"]["auteur"] == "bmartin" and d["Connexion VPN"]["cat"] == "reseau"
    assert c.post("/api/import", json={"cat": "reseau", "fichiers": []}).status_code == 400
    assert c.post("/api/import", json={"cat": "inconnu", "fichiers": fichiers}).status_code == 400
    url = c.post("/api/images", content=PNG, headers={"Content-Type": "image/png"}).json()["url"]
    c.post("/api/memos", json={"titre": "Schéma / réseau", "cat": "reseau", "md": f"![schéma]({url})"})
    c.post("/api/deconnexion"); admin(c)
    r = c.get("/api/export")
    assert r.status_code == 200 and r.headers["content-type"] == "application/zip"
    z = zipfile.ZipFile(io.BytesIO(r.content)); noms = z.namelist()
    assert "Réseau/Connexion VPN.md" in noms and "Réseau/Schéma - réseau.md" in noms
    assert z.read("Réseau/Connexion VPN.md").decode().startswith("# Connexion VPN")
    img = [n for n in noms if n.startswith("images/")]
    assert len(img) == 1 and z.read(img[0]) == PNG and "../images/" in z.read("Réseau/Schéma - réseau.md").decode()


def test_role_tout(equipe):
    main, c = equipe
    admin(c)                                                                                  # compte principal = « Tout »
    t_tmp = c.post("/api/utilisateurs", json={"nom": "Toute Puissante", "login": "tp", "role": "tout"}).json()["mot_de_passe_temporaire"]
    a_tmp = c.post("/api/utilisateurs", json={"nom": "Alice Admin", "login": "alice", "role": "admin"}).json()["mot_de_passe_temporaire"]
    c.post("/api/deconnexion")
    connecter(c, "alice", a_tmp); c.post("/api/motdepasse", json={"ancien": a_tmp, "nouveau": "Alice a un bon mot de passe"})
    # un administrateur gère le contenu et les comptes simples…
    assert c.get("/api/journal").status_code == 200 and c.get("/api/export").status_code == 200
    assert c.post("/api/utilisateurs", json={"nom": "Rémi Rédac", "login": "remi", "role": "redacteur"}).status_code == 200
    assert c.put("/api/utilisateurs/remi", json={"actif": False}).status_code == 200
    # …mais pas les administrateurs ni les « Tout »
    assert c.post("/api/utilisateurs", json={"nom": "Autre Admin", "login": "aa", "role": "admin"}).status_code == 403
    assert c.post("/api/utilisateurs", json={"nom": "Autre Tout", "login": "at", "role": "tout"}).status_code == 403
    assert c.put("/api/utilisateurs/remi", json={"role": "admin"}).status_code == 403          # pas de promotion
    assert c.put("/api/utilisateurs/alice", json={"role": "tout"}).status_code == 400          # pas d'auto-promotion
    for verbe, url, corps in (("put", "/api/utilisateurs/tp", {"actif": False}), ("post", "/api/utilisateurs/tp/reinitialiser", None),
                              ("delete", "/api/utilisateurs/tp", None)):
        r = getattr(c, verbe)(url, json=corps) if corps is not None else getattr(c, verbe)(url)
        assert r.status_code == 403, (verbe, url)
    c.post("/api/deconnexion")
    # un compte « Tout » gère aussi les administrateurs
    connecter(c, "tp", t_tmp); c.post("/api/motdepasse", json={"ancien": t_tmp, "nouveau": "Toute puissante solide"})
    assert c.put("/api/utilisateurs/alice", json={"role": "redacteur"}).status_code == 200
    assert c.post("/api/utilisateurs", json={"nom": "Nouvel Admin", "login": "na", "role": "admin"}).status_code == 200
    assert c.delete("/api/utilisateurs/na").status_code == 200
    assert c.put("/api/utilisateurs/tp", json={"role": "admin"}).status_code == 400            # ne peut pas se rétrograder
    assert c.get("/api/domaines").status_code == 200                                            # tous les droits d'admin


# ------------------------------------------------------------------ Paramètres : apparence et sauvegarde réseau
def test_parametres_apparence(equipe):
    main, c = equipe
    admin(c)
    assert c.put("/api/parametres/apparence", json={"nom": "Wiki Infra", "couleur": "#22AA88"}).status_code == 200
    page = c.get("/").text
    assert "<title>Wiki Infra</title>" in page and "--accent:#22aa88" in page and c.get("/manifest.webmanifest").json()["name"] == "Wiki Infra"
    assert c.get("/api/session").json()["nom_appli"] == "Wiki Infra"
    assert c.put("/api/parametres/apparence", json={"nom": "X", "couleur": "#22aa88"}).status_code == 400
    assert c.put("/api/parametres/apparence", json={"nom": "Ok ok", "couleur": "vert"}).status_code == 400
    a_tmp = c.post("/api/utilisateurs", json={"nom": "Alice Admin", "login": "alice", "role": "admin"}).json()["mot_de_passe_temporaire"]
    c.post("/api/deconnexion"); connecter(c, "alice", a_tmp); c.post("/api/motdepasse", json={"ancien": a_tmp, "nouveau": "Alice a un bon mot de passe"})
    assert c.put("/api/parametres/apparence", json={"nom": "Pirate", "couleur": "#000000"}).status_code == 403   # réservé à « Tout »
    r = c.get("/api/parametres").json()
    assert r["sauvegarde"] is None and r["modifiable"] is False


@pytest.fixture()
def partage(tmp_path):
    import socket, subprocess, time as t
    pytest.importorskip("impacket"); pytest.importorskip("smbclient")
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    dossier = tmp_path / "partage"; dossier.mkdir()
    p = subprocess.Popen([sys.executable, str(RACINE / "tests" / "serveur_smb.py"), str(port), str(dossier), "sauvegarde", "MotDePasse-Test1"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        try: socket.create_connection(("127.0.0.1", port), timeout=.2).close(); break
        except OSError: t.sleep(.1)
    yield port, dossier
    p.terminate(); p.wait(5)


def test_sauvegarde_reseau(equipe, partage):
    import tarfile, zipfile
    main, c = equipe
    port, dossier = partage
    admin(c)
    chemin = f"\\\\127.0.0.1:{port}\\SAUVEGARDES\\documentation"
    base = {"chemin": chemin, "utilisateur": "sauvegarde", "heure": "03:10", "jours": 7, "lisible": True, "complete": True}
    # chemin invalide, mot de passe manquant
    assert c.put("/api/parametres/sauvegarde", json={**base, "chemin": "C:\\dossier"}).status_code == 400
    assert c.put("/api/parametres/sauvegarde", json={**base, "chemin": "\\\\serveur\\partage\\..\\x"}).status_code == 400
    assert c.put("/api/parametres/sauvegarde", json={**base, "actif": True}).status_code == 400
    # test de connexion : mauvais mot de passe, mauvais partage, puis bon
    r = c.post("/api/parametres/sauvegarde/tester", json={**base, "mdp": "faux"}).json()
    assert r["ok"] is False and "refusé" in r["message"]
    r = c.post("/api/parametres/sauvegarde/tester", json={**base, "chemin": f"\\\\127.0.0.1:{port}\\INCONNU", "mdp": "MotDePasse-Test1"}).json()
    assert r["ok"] is False and "introuvable" in r["message"].lower()
    r = c.post("/api/parametres/sauvegarde/tester", json={**base, "mdp": "MotDePasse-Test1"}).json()
    assert r["ok"] is True, r
    assert not any((dossier / "documentation").iterdir())                                            # le fichier de test est retiré
    # enregistrement : le mot de passe est chiffré et jamais renvoyé
    r = c.put("/api/parametres/sauvegarde", json={**base, "actif": True, "mdp": "MotDePasse-Test1"})
    assert r.status_code == 200 and r.json()["sauvegarde"]["mdp_enregistre"] is True and "mdp" not in r.json()["sauvegarde"]
    assert "MotDePasse-Test1" not in (Path(main.DATA) / "reglages.json").read_text()
    assert "MotDePasse-Test1" not in json.dumps(c.get("/api/parametres").json())
    # une vieille archive à faire tourner, et un fichier étranger à ne pas toucher
    (dossier / "documentation" / "codexyon-2020-01-01_020000-memos.zip").write_bytes(b"vieux")
    (dossier / "documentation" / "autre-fichier.txt").write_bytes(b"pas a nous")
    r = c.post("/api/parametres/sauvegarde/lancer").json()
    assert r["ok"] is True and len(r["fichiers"]) == 2, r
    noms = sorted(f.name for f in (dossier / "documentation").iterdir())
    assert "codexyon-2020-01-01_020000-memos.zip" not in noms and "autre-fichier.txt" in noms
    zipf = next(dossier / "documentation" / n for n in noms if n.endswith("-memos.zip"))
    assert any(n.endswith("Bienvenue.md") for n in zipfile.ZipFile(zipf).namelist())                 # lisible
    tarf = next(dossier / "documentation" / n for n in noms if n.endswith("-complete.tar.gz"))
    membres = tarfile.open(tarf).getnames()
    assert "data/memos.enc" in membres and "data/utilisateurs.json" in membres                       # restaurable
    p = c.get("/api/parametres").json()["sauvegarde"]
    assert p["dernier"]["ok"] is True and p["actif"] is True
    actions = [l["action"] for l in c.get("/api/journal").json()["lignes"]]
    assert "sauvegarde_reseau" in actions and "parametres_sauvegarde" in actions
    # un échec est noté, sans planter
    c.put("/api/parametres/sauvegarde", json={**base, "chemin": f"\\\\127.0.0.1:1\\SAUVEGARDES", "actif": True})
    r = c.post("/api/parametres/sauvegarde/lancer").json()
    assert r["ok"] is False and r["message"]
    assert "sauvegarde_reseau_echec" in [l["action"] for l in c.get("/api/journal").json()["lignes"]]


# ------------------------------------------------------------------ nouveautés : fichiers joints, mise en forme, proxy
def pdf_test(texte):
    flux = b"BT /F1 16 Tf 30 120 Td (" + texte.encode() + b") Tj ET"
    objs = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
            b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 400 200]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>",
            b"<</Length %d>>stream\n" % len(flux) + flux + b"\nendstream", b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
    out = bytearray(b"%PDF-1.4\n"); pos = []
    for i, o in enumerate(objs, 1): pos.append(len(out)); out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    x = len(out); out += b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % q for q in pos)
    out += b"trailer\n<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF\n" % x
    return bytes(out)


def envoyer(c, nom, contenu):
    return c.post("/api/fichiers", content=contenu, headers={"X-Nom": nom, "Content-Type": "application/octet-stream"})


def test_fichiers_joints(equipe):
    main, c = equipe
    connecter(c, "cleroy", "Chloe a un bon mot de passe")
    assert envoyer(c, "a.sh", b"echo").status_code == 403                      # un lecteur ne joint rien
    c.post("/api/deconnexion"); connecter(c, "bmartin", "Bruno a un bon mot de passe")
    assert envoyer(c, "outil.exe", b"MZ").status_code == 415
    assert envoyer(c, "faux.pdf", b"MZ\x00binaire").status_code == 415
    assert envoyer(c, "binaire.sh", b"\x00\x01\x02").status_code == 415
    sh = envoyer(c, "deploiement.sh", b"#!/bin/bash\nsudo hostnamectl set-hostname srv-web01\n").json()
    pdf = envoyer(c, "procedure.pdf", pdf_test("Restauration Kubernetes")).json()
    assert sh["ok"] and pdf["ok"] and sh["nom"] == "deploiement.sh"
    # chiffré sur le disque, nom compris dans le contenu
    brut = (Path(main.CFG["donnees"]) / "fichiers" / (sh["url"].split("/")[-1] + ".enc")).read_bytes()
    assert b"hostnamectl" not in brut
    # téléchargement et lecture
    r = c.get(sh["url"]); assert r.status_code == 200 and b"hostnamectl" in r.content and "attachment" in r.headers["content-disposition"]
    assert c.get(sh["url"] + "?voir=1").headers["content-type"].startswith("text/plain")
    r = c.get(pdf["url"] + "?voir=1"); assert r.headers["content-type"] == "application/pdf" and r.headers["x-frame-options"] == "SAMEORIGIN"
    # le texte des fichiers est cherchable depuis le mémo
    md = f'Procédure.\n\n[deploiement.sh]({sh["url"]} "1 Ko")\n\n[procedure.pdf]({pdf["url"]} "1 Ko")\n'
    mid = c.post("/api/memos", json={"titre": "Serveur web", "cat": "methodo", "md": md}).json()["id"]
    plein = next(f for f in c.get("/api/donnees").json()["fiches"] if f["id"] == mid)["plein"]
    assert "hostnamectl" in plein and "Kubernetes" in plein
    # Paramètres > Fichiers : admin seulement, usage, suppression protégée
    assert c.get("/api/fichiers").status_code == 403
    c.post("/api/deconnexion"); admin(c)
    liste = c.get("/api/fichiers").json()["fichiers"]
    assert {x["nom"] for x in liste} >= {"deploiement.sh", "procedure.pdf"} and all(x["memos"] for x in liste if x["genre"] == "fichier")
    fid = sh["url"].split("/")[-1]
    assert c.delete(f"/api/fichiers/{fid}").status_code == 409
    assert c.delete(f"/api/fichiers/{fid}?force=1").status_code == 200 and c.get(sh["url"]).status_code == 404
    seul = envoyer(c, "seul.txt", b"note").json()["url"].split("/")[-1]
    assert c.delete(f"/api/fichiers/{seul}").status_code == 200
    # export .zip : les fichiers partent avec les mémos
    import io, zipfile
    z = zipfile.ZipFile(io.BytesIO(c.get("/api/export").content))
    assert any(n.endswith("procedure.pdf") for n in z.namelist())


def test_mise_en_forme_police_taille(equipe):
    main, c = equipe
    connecter(c, "bmartin", "Bruno a un bon mot de passe")
    md = "{{rouge grande|Attention}} et {{pirate|refusé}} et {{serif|<b>x</b>}}\n\n```bash\necho '{{rouge|pas dans le code}}'\n```\n"
    r = c.post("/api/memos", json={"titre": "Styles", "cat": "methodo", "md": md, "police": "serif", "taille": "grande"}).json()
    f = next(x for x in c.get("/api/donnees").json()["fiches"] if x["id"] == r["id"])
    assert '<span class="t-rouge t-grande">Attention</span>' in f["html"]
    assert "{{pirate|refusé}}" in f["html"]                                   # style inconnu : laissé tel quel
    assert "<b>x</b>" not in f["html"]                                         # le HTML reste échappé
    assert "{{rouge|pas dans le code}}" in f["html"]                           # jamais dans un bloc de code
    assert f["police"] == "serif" and f["taille"] == "grande"
    r2 = c.post("/api/memos", json={"titre": "Styles 2", "cat": "methodo", "md": "x", "police": "comic", "taille": "énorme"}).json()
    f2 = next(x for x in c.get("/api/donnees").json()["fiches"] if x["id"] == r2["id"])
    assert f2["police"] == "" and f2["taille"] == ""


def test_cache_des_donnees(equipe):
    _, c = equipe
    admin(c)
    r = c.get("/api/donnees"); etag = r.headers["etag"]
    assert c.get("/api/donnees", headers={"If-None-Match": etag}).status_code == 304
    c.post("/api/memos", json={"titre": "Nouveau", "cat": "methodo", "md": "x"})
    assert c.get("/api/donnees", headers={"If-None-Match": etag}).status_code == 200


def test_adresse_reelle_derriere_un_proxy(tmp_path, monkeypatch):
    cfg = {"donnees": str(tmp_path / "data"), "fichier_cle": str(tmp_path / "cle"), "proxys_de_confiance": ["192.168.1.50/32"],
           "reseaux_autorises": ["0.0.0.0/0", "::/0"]}
    (tmp_path / "config.json").write_text(json.dumps(cfg)); monkeypatch.setenv("CODEX_CONFIG", str(tmp_path / "config.json"))
    sys.path.insert(0, str(RACINE / "app"))
    if "main" in sys.modules: del sys.modules["main"]
    main = importlib.import_module("main")
    class R:
        def __init__(s, ip, h): s.client = type("c", (), {"host": ip}); s.headers = h
    assert main.ip_client(R("192.168.1.50", {"x-forwarded-for": "203.0.113.7"})) == "203.0.113.7"
    assert main.ip_client(R("192.168.1.50", {"x-forwarded-for": "10.0.0.1, 203.0.113.7"})) == "203.0.113.7"   # début inventé ignoré
    assert main.ip_client(R("192.168.1.20", {"x-forwarded-for": "1.2.3.4"})) == "192.168.1.20"                # pas un proxy de confiance
    sys.path.remove(str(RACINE / "app"))
