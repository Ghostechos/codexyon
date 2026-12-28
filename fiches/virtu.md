=== docker-base | Docker : l'essentiel | Images, conteneurs, volumes, réseaux et nettoyage | docker, conteneurs, images

## Commandes

```bash
docker ps -a                                    # conteneurs (y compris arrêtés)
docker images
docker run -d --name web -p 8080:80 --restart unless-stopped nginx:1.27
docker logs -f --tail 100 web
docker exec -it web sh                          # entrer dans un conteneur
docker inspect web | less
docker stats                                    # CPU / RAM en direct
docker restart web ; docker stop web ; docker rm web
```

```bash
docker volume ls ; docker network ls
docker cp web:/etc/nginx/nginx.conf .           # sortir un fichier
docker system df                                # espace utilisé
docker image prune -a                           # images non utilisées
docker builder prune                            # cache de construction
docker system prune                             # tout ce qui est arrêté et inutilisé (demande confirmation)
```

Construire une image :

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
USER 1000
CMD ["python", "app.py"]
```

```bash
docker build -t monappli:1.0 .
```

## Bonnes pratiques

- Fixe les **versions** des images (`nginx:1.27`, pas `latest`) pour des mises à jour maîtrisées.
- Les données vont dans des **volumes** ou des montages : un conteneur se jette et se recrée.
- N'expose un port que si c'est nécessaire ; `-p 127.0.0.1:8080:80` pour le limiter à la machine.
- Fais tourner l'appli avec un utilisateur non root (`USER` dans le Dockerfile).
- Ne mets jamais de mot de passe dans l'image : variables d'environnement, fichier `.env` en 600 ou secrets.
- Le groupe `docker` équivaut à root : n'y ajoute que des administrateurs.

=== docker-compose | Docker Compose | Décrire une application multi-conteneurs | docker compose, yaml, stack

`compose.yaml` :

```yaml
services:
  app:
    image: ghcr.io/exemple/appli:2.4
    restart: unless-stopped
    env_file: .env
    ports:
      - "8080:8080"
    volumes:
      - ./data:/data
    depends_on:
      db:
        condition: service_healthy

  db:
    image: mariadb:11.4
    restart: unless-stopped
    environment:
      MARIADB_DATABASE: appli
      MARIADB_USER: appli
      MARIADB_PASSWORD: ${DB_PASSWORD}
      MARIADB_ROOT_PASSWORD: ${DB_ROOT_PASSWORD}
    volumes:
      - ./db:/var/lib/mysql
    healthcheck:
      test: ["CMD", "healthcheck.sh", "--connect", "--innodb_initialized"]
      interval: 10s
      retries: 5
```

## Commandes

```bash
docker compose up -d                    # créer / mettre à jour
docker compose ps
docker compose logs -f app
docker compose pull && docker compose up -d     # mettre à jour les images
docker compose down                     # arrêter et supprimer les conteneurs (les volumes restent)
docker compose config                   # vérifier le fichier final
docker compose exec db sh
```

## Bonnes pratiques

- Un dossier par application : `compose.yaml`, `.env` (chmod 600) et les données au même endroit, facile à sauvegarder.
- Ne versionne pas le `.env` dans Git ; fournis un `.env.exemple` sans secrets.
- Ne mets pas la base de données en `ports:` : les conteneurs se parlent par le réseau interne de Compose.
- Avant une mise à jour : sauvegarde des données, lecture des notes de version, puis `pull` et `up -d`.
- `docker compose down -v` supprime les volumes nommés : à ne taper qu'en connaissance de cause.

=== proxmox | Proxmox VE | VM, conteneurs LXC, sauvegardes et cluster | proxmox, vm, lxc, qm, pct

## Commandes

```bash
qm list                                 # machines virtuelles
qm start 101 ; qm shutdown 101 ; qm stop 101
qm config 101
qm snapshot 101 avant-maj               # instantané
qm rollback 101 avant-maj
qm unlock 101                           # VM bloquée après une sauvegarde interrompue
```

```bash
pct list                                # conteneurs LXC
pct enter 200                           # ouvrir un shell dans le conteneur
pct start 200 ; pct stop 200
```

```bash
vzdump 101 --storage sauvegardes --mode snapshot --compress zstd
pvesm status                            # état des stockages
pvecm status                            # état du cluster
pveversion -v
apt update && apt full-upgrade          # mise à jour de l'hôte
```

## Bonnes pratiques

- Sauvegardes planifiées vers un stockage **séparé** (idéalement Proxmox Backup Server), et restauration testée.
- Un instantané n'est pas une sauvegarde : supprime-le après la mise à jour, il ralentit la VM.
- Installe l'agent QEMU dans les VM (`qemu-guest-agent`) : arrêts propres et sauvegardes cohérentes.
- Accès à l'interface web (port 8006) seulement depuis le réseau d'administration.
- Cluster : au moins 3 nœuds (ou un QDevice) pour garder le quorum.
- Configure les dépôts « no-subscription » ou « enterprise » correctement avant la première mise à jour.

=== hyperv | Hyper-V | Gérer les VM Windows en PowerShell | hyper-v, vm, windows

## Commandes

```powershell
Get-VM
Start-VM srv-test ; Stop-VM srv-test
Checkpoint-VM -Name srv-test -SnapshotName "avant-maj"
Get-VMSnapshot srv-test ; Restore-VMSnapshot -VMName srv-test -Name "avant-maj" -Confirm:$false
New-VM -Name srv-test -MemoryStartupBytes 4GB -Generation 2 -NewVHDPath D:\VM\srv-test.vhdx -NewVHDSizeBytes 80GB -SwitchName "LAN"
Set-VMProcessor srv-test -Count 2
Get-VMSwitch
Export-VM -Name srv-test -Path E:\Exports
```

## Bonnes pratiques

- VM de génération 2 avec démarrage sécurisé pour les systèmes récents.
- Disques en `.vhdx` sur un volume dédié, pas sur le disque système de l'hôte.
- Supprime les points de contrôle après usage : ils grossissent et ralentissent la VM.
- L'hôte Hyper-V ne fait **que** de la virtualisation : pas d'autres rôles dessus.
