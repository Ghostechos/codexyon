=== linux-essentiels | Commandes essentielles | Se déplacer, lire, chercher et manipuler des fichiers | fichiers, navigation, find, grep

Les commandes qu'on tape cent fois par jour sur un serveur Linux.

## Commandes

```bash
pwd                         # où suis-je ?
ls -lah                     # liste détaillée, fichiers cachés, tailles lisibles
cd -                        # revenir au dossier précédent
cp -a source/ dest/         # copie en gardant droits, dates et liens
mv ancien nouveau           # déplacer / renommer
rm -ri dossier/             # supprimer en demandant confirmation
mkdir -p a/b/c              # créer toute l'arborescence
```

```bash
cat fichier                 # afficher
less fichier                # lire page par page (q pour quitter, / pour chercher)
head -n 20 / tail -n 50     # début / fin d'un fichier
tail -f /var/log/syslog     # suivre un journal en direct
wc -l fichier               # compter les lignes
diff -u a.conf b.conf       # comparer deux fichiers
```

```bash
find / -name "*.conf" -mtime -1 2>/dev/null     # fichiers .conf modifiés depuis 24 h
find /var/log -size +100M                       # gros fichiers
grep -rni "erreur" /var/log/                    # chercher un mot partout, sans casse
grep -v "^#" fichier | grep -v "^$"             # config sans commentaires ni lignes vides
command -v nginx                                # où est installé un programme
```

```bash
tar -czf sauvegarde.tar.gz dossier/     # archiver + compresser
tar -xzf sauvegarde.tar.gz -C /cible    # extraire
tar -tzf sauvegarde.tar.gz              # voir le contenu sans extraire
```

## Bonnes pratiques

- Avant un `rm -r`, lance d'abord un `ls` sur le même chemin pour vérifier ce qui sera supprimé.
- Copie un fichier de config avant de le modifier : `cp fichier.conf fichier.conf.$(date +%F)`.
- Utilise `cp -a` plutôt que `cp -r` pour garder propriétaires et droits.
- Ajoute `2>/dev/null` aux `find` sur `/` pour masquer les « Permission denied ».
- Tape `Tab` pour compléter les chemins : moins de fautes de frappe, moins de catastrophes.

=== linux-droits | Utilisateurs, groupes et droits | Comptes, sudo, chmod, chown et ACL | utilisateurs, permissions, acl, sudo

## Commandes

```bash
id utilisateur                          # UID, GID et groupes
sudo adduser alice                      # créer un compte (Debian/Ubuntu, interactif)
sudo usermod -aG sudo alice             # ajouter à un groupe (-a sinon les autres groupes sont perdus !)
sudo passwd alice                       # changer le mot de passe
sudo passwd -l alice                    # verrouiller le compte
sudo deluser --remove-home alice        # supprimer le compte et son dossier
getent group partage                    # membres d'un groupe
last -n 20 ; lastlog                    # dernières connexions
```

```bash
chmod 640 fichier                       # rw- r-- ---
chmod -R u=rwX,g=rX,o= dossier/         # X majuscule : exécution seulement sur les dossiers
chown -R alice:partage dossier/
chmod g+s dossier/                      # les nouveaux fichiers héritent du groupe du dossier
```

| Valeur | Droits | Usage typique |
|---|---|---|
| 600 | rw- --- --- | clés privées, fichiers de secrets |
| 640 | rw- r-- --- | fichiers de config lus par un groupe de service |
| 644 | rw- r-- r-- | fichiers publics |
| 750 | rwx r-x --- | dossiers d'équipe |
| 755 | rwx r-x r-x | dossiers et scripts publics |

```bash
getfacl dossier/                                 # voir les ACL
setfacl -R -m u:bob:rX dossier/                  # bob en lecture
setfacl -R -m d:u:bob:rX dossier/                # idem pour les futurs fichiers (défaut)
setfacl -x u:bob dossier/                        # retirer bob
sudo visudo                                      # éditer sudoers proprement
sudo visudo -f /etc/sudoers.d/backup             # règle à part, plus lisible
```

## Bonnes pratiques

- **Jamais** de `chmod 777` : trouve le bon propriétaire ou le bon groupe à la place.
- Un compte par personne, jamais de compte partagé : c'est la base de la traçabilité.
- Donne des droits à des **groupes**, pas à des utilisateurs un par un.
- Règles sudo dans `/etc/sudoers.d/`, toujours éditées avec `visudo` (une erreur de syntaxe peut bloquer sudo).
- Désactive les comptes des personnes parties le jour même (`passwd -l`, `usermod -s /usr/sbin/nologin`).

=== linux-systemd | Services et journaux (systemd) | systemctl, journalctl et création d'un service | systemd, services, logs, journalctl

## Commandes

```bash
systemctl status nginx                  # état + dernières lignes de journal
sudo systemctl restart nginx            # redémarrer
sudo systemctl reload nginx             # recharger la config sans couper
sudo systemctl enable --now nginx       # activer au démarrage et lancer tout de suite
sudo systemctl disable --now nginx
systemctl --failed                      # services en échec
systemctl list-units --type=service --state=running
systemctl list-timers                   # tâches planifiées systemd
```

```bash
journalctl -u nginx -f                  # suivre un service en direct
journalctl -u nginx --since "1 hour ago"
journalctl -p err -b                    # erreurs depuis le dernier démarrage
journalctl -b -1                        # journal du démarrage précédent (après un crash)
journalctl --disk-usage
sudo journalctl --vacuum-time=30d       # garder 30 jours
```

Un service maison, `/etc/systemd/system/monappli.service` :

```ini
[Unit]
Description=Mon application
After=network-online.target
Wants=network-online.target

[Service]
User=monappli
WorkingDirectory=/opt/monappli
ExecStart=/opt/monappli/venv/bin/python app.py
Restart=on-failure
RestartSec=5
NoNewPrivileges=yes
PrivateTmp=yes

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload && sudo systemctl enable --now monappli
sudo systemctl edit nginx               # surcharge propre (drop-in) sans toucher au fichier d'origine
```

## Bonnes pratiques

- Préfère `reload` à `restart` quand le service le permet : pas de coupure.
- Teste la config avant de recharger (`nginx -t`, `apache2ctl configtest`, `sshd -t`).
- Pour modifier un service fourni par un paquet, utilise `systemctl edit` : la mise à jour du paquet n'écrasera pas ta modification.
- Fais tourner tes services avec un compte dédié, jamais en root sans raison.
- Limite la taille du journal (`SystemMaxUse=` dans `/etc/systemd/journald.conf`) sur les petits disques.

=== linux-disques | Disques, partitions, LVM et RAID | lsblk, montages, fstab, LVM et mdadm | disques, lvm, raid, fstab, mdadm

## Commandes

```bash
lsblk -f                                # disques, partitions, systèmes de fichiers, UUID
df -hT                                  # espace utilisé par montage
du -sh /var/* | sort -h                 # qui prend de la place
sudo blkid                              # UUID des partitions
sudo smartctl -a /dev/sda               # santé d'un disque (paquet smartmontools)
```

```bash
sudo parted /dev/sdb mklabel gpt
sudo parted -a optimal /dev/sdb mkpart primary ext4 0% 100%
sudo mkfs.ext4 -L donnees /dev/sdb1
sudo mount /dev/sdb1 /mnt/donnees
```

Ligne `/etc/fstab` (toujours par UUID) :

```
UUID=1234-abcd  /mnt/donnees  ext4  defaults,nofail  0  2
```

```bash
sudo findmnt --verify                   # vérifier fstab avant de redémarrer
sudo mount -a                           # monter tout ce qui est dans fstab
```

LVM :

```bash
sudo pvcreate /dev/sdb1
sudo vgcreate vg_data /dev/sdb1
sudo lvcreate -n lv_web -L 50G vg_data
sudo lvextend -r -L +20G /dev/vg_data/lv_web     # agrandir ET le système de fichiers (-r)
sudo pvs ; sudo vgs ; sudo lvs
```

RAID logiciel (mdadm) :

```bash
cat /proc/mdstat                                  # état rapide
sudo mdadm --detail /dev/md0
sudo mdadm /dev/md0 --fail /dev/sdc1 --remove /dev/sdc1    # sortir un disque mort
sudo mdadm /dev/md0 --add /dev/sdd1                        # ajouter le remplaçant (reconstruction)
sudo mdadm --detail --scan | sudo tee -a /etc/mdadm/mdadm.conf
sudo update-initramfs -u
```

## Bonnes pratiques

- Dans fstab, utilise **l'UUID** (les noms `/dev/sdX` peuvent changer) et `nofail` pour les disques de données.
- Lance `findmnt --verify` avant un redémarrage : une erreur dans fstab peut bloquer le démarrage.
- Un RAID **n'est pas une sauvegarde** : il protège d'une panne de disque, pas d'une suppression ni d'un ransomware.
- Surveille SMART et `/proc/mdstat`, avec une alerte automatique.
- Laisse de l'espace libre dans le groupe LVM pour les snapshots et les agrandissements.

=== linux-reseau | Réseau sous Linux | ip, ss, netplan, nmcli, résolution DNS | ip, ss, netplan, nmcli

## Commandes

```bash
ip -br a                                # adresses IP, format court
ip r                                    # table de routage
ip -br link                             # interfaces et état
ip neigh                                # table ARP
ss -tulpn                               # ports en écoute et programme associé
ss -tn state established                # connexions ouvertes
resolvectl status                       # DNS utilisés (systemd-resolved)
hostnamectl set-hostname srv-web01
```

IP fixe avec netplan (Ubuntu), `/etc/netplan/01-lan.yaml` :

```yaml
network:
  version: 2
  ethernets:
    eno1:
      dhcp4: false
      addresses: [192.168.1.20/24]
      routes:
        - to: default
          via: 192.168.1.1
      nameservers:
        addresses: [192.168.1.1, 9.9.9.9]
```

```bash
sudo netplan try                        # applique et annule tout seul sans confirmation en 120 s
sudo netplan apply
```

Avec NetworkManager :

```bash
nmcli con show
sudo nmcli con mod "Wired connection 1" ipv4.method manual \
  ipv4.addresses 192.168.1.20/24 ipv4.gateway 192.168.1.1 ipv4.dns "192.168.1.1"
sudo nmcli con up "Wired connection 1"
```

## Bonnes pratiques

- À distance, utilise `netplan try` : si tu perds la main, la config revient toute seule.
- Garde une console de secours (iDRAC/iLO, Proxmox, écran) avant de toucher au réseau d'un serveur distant.
- Réserve les IP des serveurs hors de la plage DHCP, et note-les dans ta documentation.
- `ss -tulpn` après chaque installation : tout port ouvert doit avoir une raison.

=== linux-ssh | SSH : connexion et clés | Clés, config client, tunnels et copie de fichiers | ssh, scp, rsync, clés

## Commandes

```bash
ssh-keygen -t ed25519 -C "moi@poste"            # créer une paire de clés
ssh-copy-id -i ~/.ssh/id_ed25519.pub admin@srv  # installer la clé sur le serveur
ssh -p 2222 admin@srv
ssh -J admin@bastion admin@srv-interne          # rebond via un bastion
```

`~/.ssh/config` :

```
Host nas
    HostName 192.168.1.10
    User admin
    Port 22
    IdentityFile ~/.ssh/id_ed25519
```

```bash
scp fichier nas:/tmp/                           # copier vers le serveur
rsync -avh --progress dossier/ nas:/sauvegarde/ # synchro (reprend là où ça s'est arrêté)
ssh -L 8080:127.0.0.1:80 nas                    # tunnel : localhost:8080 → port 80 du serveur
ssh-keygen -R ancienne-ip                       # oublier une empreinte après réinstallation
```

Sous Windows : `ssh` et `ssh-keygen` sont fournis dans PowerShell (client OpenSSH intégré).

## Bonnes pratiques

- Clés **ed25519** protégées par une phrase de passe, avec `ssh-agent` pour ne pas la retaper.
- Côté serveur : `PasswordAuthentication no` et `PermitRootLogin no` (voir la fiche Durcissement Linux).
- Une clé par poste : si un PC est perdu, tu retires une seule ligne de `authorized_keys`.
- Vérifie l'empreinte du serveur à la première connexion, surtout hors de ton réseau.
- Ne copie jamais une clé privée par mail ou messagerie.

=== linux-paquets | Paquets et mises à jour (APT) | Installer, mettre à jour, nettoyer, mises à jour automatiques | apt, paquets, mises à jour

## Commandes

```bash
sudo apt update                         # rafraîchir la liste des paquets
apt list --upgradable
sudo apt full-upgrade                   # tout mettre à jour
sudo apt install --no-install-recommends paquet
sudo apt remove --purge paquet          # supprimer avec sa config
sudo apt autoremove --purge             # dépendances devenues inutiles
apt policy paquet                       # version installée / disponible
dpkg -l | grep nginx                    # paquets installés
apt-mark hold paquet                    # bloquer une version
[ -f /var/run/reboot-required ] && echo "Redémarrage nécessaire"
```

Mises à jour de sécurité automatiques :

```bash
sudo apt install unattended-upgrades
sudo dpkg-reconfigure -plow unattended-upgrades
cat /var/log/unattended-upgrades/unattended-upgrades.log
```

## Bonnes pratiques

- Mises à jour de sécurité automatiques ; mises à jour majeures à la main, après une sauvegarde.
- Lis la liste de `apt full-upgrade` avant de valider : une suppression de paquet inattendue est un signal d'alarme.
- N'ajoute que des dépôts officiels ou d'éditeurs de confiance, avec leur clé dans `/etc/apt/keyrings/`.
- Planifie un créneau de redémarrage régulier pour appliquer les mises à jour du noyau.

=== linux-planif | Tâches planifiées | cron, crontab et timers systemd | cron, crontab, timer

## Commandes

```bash
crontab -e                              # éditer ses tâches
crontab -l                              # les lister
sudo crontab -u www-data -l
ls /etc/cron.d/ /etc/cron.daily/
```

Format : minute, heure, jour du mois, mois, jour de la semaine.

```
# m  h  jdm mois jds  commande
30   2  *   *    *    /usr/local/bin/sauvegarde.sh >> /var/log/sauvegarde.log 2>&1
*/15 *  *   *    *    /usr/local/bin/verif.sh
0    8  *   *    1-5  /usr/local/bin/rapport.sh       # du lundi au vendredi à 8 h
```

Timer systemd (plus traçable) : `/etc/systemd/system/sauvegarde.timer`

```ini
[Timer]
OnCalendar=*-*-* 02:30
Persistent=true            # rattrape la tâche si la machine était éteinte

[Install]
WantedBy=timers.target
```

```bash
sudo systemctl enable --now sauvegarde.timer
systemctl list-timers
```

## Bonnes pratiques

- Chemins **complets** dans cron (`/usr/bin/rsync`) : l'environnement de cron est minimal.
- Redirige toujours la sortie vers un journal, sinon les erreurs disparaissent.
- Pour les tâches importantes, préfère un timer systemd : journaux dans `journalctl`, rattrapage avec `Persistent=true`.
- Teste le script à la main, avec le même utilisateur, avant de le planifier.
- Ajoute une alerte en cas d'échec (mail, Discord, supervision).

=== linux-perf | Processus et performances | CPU, mémoire, disque, processus bloqués | top, htop, mémoire, processus, lsof

## Commandes

```bash
uptime                                  # charge moyenne 1 / 5 / 15 min
htop                                    # vue interactive (F6 pour trier)
ps aux --sort=-%mem | head              # processus qui consomment le plus de mémoire
ps aux --sort=-%cpu | head
free -h                                 # mémoire ; regarde la colonne « available »
vmstat 2                                # CPU, mémoire, swap, attente disque toutes les 2 s
iostat -xz 2                            # charge des disques (paquet sysstat)
sudo iotop -o                           # qui écrit sur le disque
```

```bash
sudo lsof -i :443                       # quel processus tient le port 443
sudo lsof +L1                           # fichiers supprimés encore ouverts (espace disque « fantôme »)
kill PID                                # arrêt propre (SIGTERM)
kill -9 PID                             # arrêt forcé, en dernier recours
pkill -f "nom_du_script"
dmesg -T | tail -50                     # messages du noyau (erreurs disque, OOM killer)
journalctl -k | grep -i "out of memory"
```

## Bonnes pratiques

- Une charge élevée ne veut pas dire CPU saturé : regarde `wa` (attente disque) dans `top` ou `vmstat`.
- Disque plein alors que `du` ne trouve rien : un fichier supprimé est encore ouvert, `lsof +L1` le montre.
- Essaie `kill` avant `kill -9` : le programme peut alors fermer proprement ses fichiers.
- Note une « ligne de base » (CPU, RAM, disque normal) : sans elle, impossible de dire ce qui est anormal.
