# Codexyon

Documentation technique d'équipe pour les administrateurs système, réseau et cybersécurité : des fiches avec **commandes prêtes à copier** et **bonnes pratiques**, et les **mémos de votre équipe**, au même endroit. Chaque utilisateur se connecte avec un compte créé par un administrateur dans le **panneau Utilisateurs**. Rien d'autre à installer ni à relier.

Le nom affiché, la couleur et les droits se choisissent à l'installation. Vous pouvez l'appeler « DocIT », « Wiki Infra » ou ce que vous voulez.

![Accueil](docs/captures/accueil.png)

## Ce que ça fait

- **Part de zéro** : au premier démarrage, l'appli installe 4 domaines et 6 fiches d'exemple (bien démarrer, Linux, réseau, cybersécurité) et un petit glossaire. Ce sont des mémos ordinaires : l'administrateur les modifie ou les supprime librement. Votre équipe écrit le reste.
- **Mémos d'équipe** : chaque rédacteur ajoute ses procédures en Markdown, avec un modèle « Commandes / Bonnes pratiques » et un aperçu. Elles apparaissent dans les domaines, la recherche et l'index, avec leur auteur.
- **Panneau Domaines** pour les administrateurs : créer les domaines, changer leur nom, leur description et leur couleur, les supprimer (avec leurs mémos si besoin). Les domaines d'exemple se gèrent exactement comme les autres.
- **Panneau Utilisateurs** pour les administrateurs : créer les comptes, choisir leur rôle, les désactiver, leur donner un nouveau mot de passe, les supprimer.
- **Recherche instantanée** (`Ctrl + K`), favoris, fiches récentes, impression, mode sombre et mode clair.
- **Utilisable sur téléphone** et installable sur l'écran d'accueil.

## Sécurité

| | |
|---|---|
| Connexion | Comptes créés par un administrateur, avec un **mot de passe temporaire à changer à la première connexion**. Mots de passe hachés avec scrypt, jamais stockés en clair |
| Droits | Trois rôles (lecteur, rédacteur, administrateur), choisis dans le panneau Utilisateurs. Un changement de rôle ou une désactivation s'applique tout de suite |
| Données | Mémos **chiffrés sur le disque** (AES-256-GCM) avec une clé serveur rangée à part, et 20 versions précédentes conservées |
| Attaques | Limite d'essais par adresse et par compte, sessions à durée limitée, protection CSRF, en-têtes de sécurité, HTML brut interdit dans les mémos |
| Traçabilité | **Journal d'audit** (connexions, échecs, créations, modifications, suppressions) dans un fichier, dans les journaux du service, et consultable par les administrateurs |
| Réseau | Accès limité aux réseaux autorisés (réseaux privés par défaut) ; à placer derrière un reverse proxy **HTTPS** |

Détails et signalement d'une faille : [SECURITY.md](SECURITY.md).

## Installation

Prérequis : un serveur Linux Debian 12 ou Ubuntu 22.04 (ou plus récent), avec un accès à Internet pendant l'installation. Il faut Python 3.11 ou plus : si le système a une version plus ancienne (Ubuntu 22.04 a Python 3.10), le script installe Python 3.11 tout seul.

```bash
git clone https://github.com/Ghostechos/codexyon.git
cd codexyon
sudo bash install.sh
```

Le script commence par demander **comment installer** :

```
  Comment veux-tu installer Codexyon ?

    1  Service Linux (sans Docker)
       Python + systemd. Le plus léger, idéal sur une VM ou un serveur dédié.

    2  Docker
       Un conteneur isolé. Pratique si le serveur fait déjà tourner Docker.
```

Il pose ensuite les mêmes questions dans les deux cas :
- nom de l'appli ;
- **port** : il propose un port libre et refuse un port déjà pris ;
- couleur ;
- identifiant et mot de passe du compte administrateur principal.

Il installe et démarre ensuite l'appli. En mode Docker, il propose d'installer Docker s'il n'est pas déjà là. À la fin, il affiche l'adresse et l'**arborescence de ce qui a été installé**. Connectez-vous avec le compte administrateur, puis créez les comptes de l'équipe dans le menu **Utilisateurs**.

| | Service Linux | Docker |
|---|---|---|
| Installé dans | `/opt/codexyon`, `/etc/codexyon`, `/var/lib/codexyon` | `/opt/codexyon-docker` |
| Démarrage automatique | service systemd `codexyon` | conteneur `restart: unless-stopped` |
| Protections | compte système dédié, systemd durci | utilisateur non root, lecture seule, `cap_drop: ALL` |

**Options**, pour ne pas répondre aux questions :

```bash
sudo bash install.sh --mode systeme     # service Linux, sans Docker
sudo bash install.sh --mode docker      # Docker
sudo bash install.sh --port 8087        # port choisi d'avance
```

**Mise à jour** : `git pull`, puis relancez `sudo bash install.sh`. Le script reconnaît l'installation existante et son mode. Il garde la configuration, la clé, les comptes et les mémos, et propose de changer de port.

Avant d'ouvrir l'accès aux utilisateurs, mettez l'appli derrière HTTPS : voir [docs/installation.md](docs/installation.md).

## Arborescence du dépôt

```
codexyon/
├── install.sh               installation : service Linux ou Docker, au choix
├── app/                     l'application
│   ├── main.py              le serveur (API, comptes, chiffrement, journal)
│   ├── static/              la page web, les polices et les icônes
│   └── contenu/base.json    les fiches de démonstration, prêtes à servir
├── fiches/                  les fiches de démonstration en Markdown (un fichier par domaine) + le glossaire
├── outils/                  regénèrent app/static et app/contenu à partir de fiches/
├── docs/                    installation, utilisateurs, exploitation, captures d'écran
├── tests/                   tests automatiques (pytest)
├── Dockerfile               image Docker
├── docker-compose.yml       conteneur et ses protections
├── deploiement/             script de démarrage du conteneur
├── config.example.json      exemple de configuration commenté dans docs/installation.md
├── .env.example             exemple pour Docker à la main (port, mot de passe admin)
├── config/  data/           vides : pour Docker à la main, jamais envoyés sur Git
└── README.md  SECURITY.md  CHANGELOG.md  LICENSE
```

## Captures

| Connexion | Mémo d'équipe | Journal d'activité |
|---|---|---|
| ![](docs/captures/connexion.png) | ![](docs/captures/memo-equipe.png) | ![](docs/captures/journal.png) |

| Panneau Domaines | Panneau Utilisateurs | Première connexion |
|---|---|---|
| ![](docs/captures/domaines.png) | ![](docs/captures/utilisateurs.png) | ![](docs/captures/premiere-connexion.png) |

*Les captures montrent une installation de démonstration nommée « DocIT Acme ».*

## Documentation

- [Installation, HTTPS, mise à jour et Docker à la main](docs/installation.md)
- [Gérer les domaines](docs/domaines.md)
- [Gérer les utilisateurs](docs/utilisateurs.md)
- [Exploitation : sauvegarde, restauration, journal, dépannage](docs/exploitation.md)

## Modifier les fiches de démonstration

Les fiches d'exemple sont copiées dans les données de l'appli au premier démarrage : ensuite, tout se modifie dans l'interface, et une fiche supprimée ne revient pas. Pour changer les exemples installés sur les **nouvelles** installations, modifiez `fiches/` (un fichier par domaine, liste des domaines dans `outils/build.py`).

```bash
python3 -m pip install markdown
bash outils/construire.sh
```

Le script régénère `app/static/index.html` et `app/contenu/base.json`. Les mémos de l'équipe ne sont pas concernés : ils se gèrent dans l'interface.

## Développement

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q tests/
```

## Licence

[MIT](LICENSE).
