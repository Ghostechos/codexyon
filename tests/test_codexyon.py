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
    assert r.status_code == 200 and r.json()["utilisateur"]["role"] == "admin"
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


# ------------------------------------------------------------------ panneau Domaines
def test_creer_modifier_supprimer_un_domaine(equipe):
    main, c = equipe
    connecter(c, "bmartin", "Bruno a un bon mot de passe")
    assert c.get("/api/domaines").status_code == 403                                     # réservé aux administrateurs
    assert c.post("/api/domaines", json={"nom": "X", "couleur": "#112233"}).status_code == 403
    c.post("/api/deconnexion"); admin(c)
    r = c.post("/api/domaines", json={"nom": "Sauvegardes", "desc": "Veeam et restic", "couleur": "#AA33CC"})
    assert r.status_code == 200, r.text; did = r.json()["id"]
    assert c.post("/api/domaines", json={"nom": "sauvegardes", "couleur": "#112233"}).status_code == 400   # nom déjà pris
    assert c.post("/api/domaines", json={"nom": "Linux", "couleur": "#112233"}).status_code == 400         # pris par la démo
    assert c.post("/api/domaines", json={"nom": "Ok", "couleur": "rouge"}).status_code == 400              # couleur invalide
    cats = {x["id"]: x for x in c.get("/api/donnees").json()["categories"]}
    assert cats[did]["nom"] == "Sauvegardes" and cats[did]["couleur"] == "#aa33cc"                         # visible même vide
    assert c.put(f"/api/domaines/{did}", json={"nom": "Sauvegarde & PRA", "desc": "", "couleur": "#00ff00"}).status_code == 200
    assert c.put("/api/domaines/linux", json={"nom": "Pas ici", "couleur": "#00ff00"}).status_code == 404  # démo : pas modifiable
    mid = c.post("/api/memos", json={"titre": "Restaurer un fichier", "cat": did, "md": "x"}).json()["id"]
    r = c.delete(f"/api/domaines/{did}")
    assert r.status_code == 400 and "1 mémo" in r.json()["detail"]                       # pas supprimable tant qu'il a des mémos
    c.delete(f"/api/memos/{mid}")
    assert did in {x["id"] for x in c.get("/api/donnees").json()["categories"]}           # reste après le dernier mémo
    assert c.delete(f"/api/domaines/{did}").status_code == 200
    assert did not in {x["id"] for x in c.get("/api/donnees").json()["categories"]}
    actions = [l["action"] for l in c.get("/api/journal").json()["lignes"]]
    for a in ("domaine_creation", "domaine_modification", "domaine_suppression"): assert a in actions, a


def test_masquer_un_domaine_de_demonstration(equipe):
    main, c = equipe
    admin(c)
    d = c.get("/api/donnees").json()
    assert any(f["cat"] == "reseau" for f in d["fiches"])
    assert c.post("/api/domaines/reseau/masquer", json={"masque": True}).status_code == 200
    d = c.get("/api/donnees").json()
    assert "reseau" not in {x["id"] for x in d["categories"]} and not any(f["cat"] == "reseau" for f in d["fiches"])
    assert all(g.get("f") != "reseau-diagnostic" for g in d["glossaire"])                  # plus de lien vers une fiche masquée
    assert c.post("/api/memos", json={"titre": "Essai", "cat": "reseau", "md": "x"}).status_code == 400   # domaine masqué : refusé
    assert c.post("/api/domaines/reseau/masquer", json={"masque": False}).status_code == 200
    assert "reseau" in {x["id"] for x in c.get("/api/donnees").json()["categories"]}
    c.post("/api/memos", json={"titre": "Mémo réseau", "cat": "reseau", "md": "x"})
    r = c.post("/api/domaines/reseau/masquer", json={"masque": True})
    assert r.status_code == 400 and "mémo" in r.json()["detail"]                          # contient un mémo de l'équipe
    assert c.post("/api/domaines/inconnu/masquer", json={"masque": True}).status_code == 404
