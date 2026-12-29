# Installation, HTTPS et mise à jour

```bash
git clone https://github.com/Ghostechos/codexyon.git && cd codexyon
sudo bash install.sh                 # menu : 1 = service Linux, 2 = Docker
```

## Mode 1 : service Linux (sans Docker)

| Élément | Emplacement |
|---|---|
| Application | `/opt/codexyon/app` (version précédente dans `/opt/codexyon/app.ancien`) |
| Configuration | `/etc/codexyon/config.json` (root, lisible par le service) |
| Clé de données | `/etc/codexyon/cle-donnees` |
| Données (mémos et images chiffrés, comptes, journal) | `/var/lib/codexyon` |
| Sauvegarde automatique | `/etc/codexyon/sauvegarde.conf`, minuteur `codexyon-sauvegarde.timer`, commandes `codexyon-sauvegarde` et `codexyon-restaurer` (voir [exploitation.md](exploitation.md)) |
| Service | `codexyon` (compte système `codexyon`, sans connexion possible, service systemd durci) |

Les commandes utiles :

```bash
systemctl status codexyon
journalctl -u codexyon -f
sudo systemctl restart codexyon       # après une modification de config.json
```

Commandes en mode service Linux. En mode Docker, ce sont `docker compose ps`, `docker compose logs -f` et `docker compose restart`, à lancer dans `/opt/codexyon-docker`.

## Mode 2 : Docker

Le script :
- installe Docker s'il est absent, après confirmation, avec le script officiel ;
- prépare `/opt/codexyon-docker`, puis construit l'image ;
- crée la clé et le compte administrateur dans un conteneur temporaire : le mot de passe n'est écrit nulle part ;
- démarre le conteneur.

```
/opt/codexyon-docker/
├── docker-compose.yml   le conteneur et ses protections
├── .env                 port publié (CODEX_PORT)
├── Dockerfile, app/     de quoi construire l'image
├── config/              config.json + cle-donnees  (à sauvegarder à part)
└── data/                mémos chiffrés, comptes, journal
```

Le conteneur tourne sans privilèges (utilisateur 10001), avec un système de fichiers en lecture seule. Il redémarre tout seul avec le serveur.

Avec Docker, toutes les requêtes semblent venir de la passerelle Docker. Le filtre `reseaux_autorises` ne voit donc pas la vraie adresse des clients : filtrez au niveau du reverse proxy ou du pare-feu.

### Docker à la main (sans le script)

```bash
cp config.example.json config/config.json     # nom, couleur… (laissez "port": 8086)
cp .env.example .env && chmod 600 .env        # CODEX_PORT et CODEX_ADMIN_MDP
sudo chown -R 10001:10001 config data
docker compose up -d --build
```

Après le premier démarrage, retirez `CODEX_ADMIN_MDP` du fichier `.env` : le compte est créé.

## Choisir ou changer le port

- À la première installation, le script propose le premier port libre à partir de 8086 et refuse un port déjà utilisé sur le serveur.
- À chaque relance, il affiche le port actuel : Entrée pour le garder, ou tapez-en un nouveau.
- Sans question : `sudo bash install.sh --port 8087`.
- Si le pare-feu `ufw` est actif, le script affiche la commande pour ouvrir le port au réseau local.
- En mode Docker, le port choisi est celui du serveur (`CODEX_PORT` dans `.env`). À l'intérieur du conteneur, l'appli écoute toujours sur 8086.

## Nom, couleur et options

Dans `config.json` :

| Clé | Rôle |
|---|---|
| `nom` | Nom affiché partout (onglet, connexion, appli installée). L'initiale sert de logo |
| `couleur` | Couleur principale, en `#rrggbb` |
| `port` | Port d'écoute (8086 par défaut) |
| `reseaux_autorises` | Réseaux d'où l'on peut se connecter (réseaux privés par défaut) |
| `proxys_de_confiance` | Adresse(s) du reverse proxy, pour journaliser la vraie adresse des clients |
| `cookie_securise` | À passer à `true` dès que l'accès se fait en HTTPS |
| `session_duree_heures`, `session_inactivite_minutes` | Durée maximale d'une session, et déconnexion après inactivité |
| `essais_max`, `blocage_minutes` | Limite d'essais de connexion |
| `admin_principal.identifiant` | Identifiant du compte administrateur principal (`admin` par défaut) |
| `mots_de_passe.longueur_min` | Longueur minimale des mots de passe choisis par les utilisateurs (12 au minimum) |

Redémarrez le service après une modification.

## Compte administrateur principal

Il est créé à l'installation et sert à créer les autres comptes (voir [utilisateurs.md](utilisateurs.md)). Pour changer son mot de passe ou le retrouver s'il est perdu :

```bash
sudo bash -c 'read -rsp "Nouveau mot de passe : " M; echo; CODEX_CONFIG=/etc/codexyon/config.json CODEX_ADMIN_MDP="$M" runuser -u codexyon --preserve-environment -- /opt/codexyon/venv/bin/python /opt/codexyon/app/main.py --admin-mdp'
# Docker :
cd /opt/codexyon-docker && sudo bash -c 'read -rsp "Nouveau mot de passe : " M; echo; CODEX_ADMIN_MDP="$M" docker compose run --rm --no-deps -e CODEX_ADMIN_MDP --entrypoint python codexyon /opt/codexyon/app/main.py --admin-mdp'
```

## HTTPS (obligatoire avant la mise en service)

Placez Codexyon derrière un reverse proxy avec un certificat de votre PKI ou de Let's Encrypt. Exemple Nginx :

```nginx
server {
    listen 443 ssl;
    server_name doc.entreprise.local;
    ssl_certificate     /etc/ssl/doc.entreprise.local.crt;
    ssl_certificate_key /etc/ssl/doc.entreprise.local.key;
    ssl_protocols TLSv1.2 TLSv1.3;
    location / {
        proxy_pass http://127.0.0.1:8086;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $remote_addr;
    }
}
server { listen 80; server_name doc.entreprise.local; return 301 https://$host$request_uri; }
```

Puis dans `config.json` :
- `"cookie_securise": true` ;
- `"proxys_de_confiance": ["127.0.0.1/32"]` ;
- si le proxy est sur la même machine, `"hote": "127.0.0.1"`, pour que l'appli ne soit plus joignable sans passer par lui.

Ne publiez pas l'appli directement sur Internet. Pour un accès depuis l'extérieur, passez par le **VPN** de l'entreprise.

## Mise à jour

```bash
cd codexyon && git pull
sudo bash install.sh          # reconnaît le mode déjà installé
```

En cas de problème, `/opt/codexyon/app.ancien` contient la version précédente. Pour y revenir : `sudo mv /opt/codexyon/app /opt/codexyon/app.casse && sudo mv /opt/codexyon/app.ancien /opt/codexyon/app && sudo systemctl restart codexyon`.
