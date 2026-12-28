=== sto-sauvegarde | Sauvegarde : règle 3-2-1, rsync et restic | Stratégie, outils et test de restauration | sauvegarde, backup, rsync, restic, 3-2-1

**Règle 3-2-1-1-0** : **3** copies des données, sur **2** supports différents, dont **1** hors site, **1** hors ligne ou immuable, et **0** erreur au test de restauration.

## Commandes

rsync :

```bash
rsync -aHAX --delete --info=progress2 /srv/data/ /mnt/sauvegarde/data/     # miroir (droits, ACL, attributs)
rsync -aHAX --delete -n /srv/data/ /mnt/sauvegarde/data/                    # -n : simulation, ne fait rien
rsync -az -e ssh /srv/data/ backup@nas:/sauvegardes/srv01/
```

restic (chiffré, dédupliqué, versions) :

```bash
export RESTIC_REPOSITORY=/mnt/sauvegarde/restic
export RESTIC_PASSWORD_FILE=/root/.restic-mdp            # chmod 600
restic init
restic backup /srv/data /etc --exclude-caches
restic snapshots
restic forget --keep-daily 7 --keep-weekly 4 --keep-monthly 12 --prune
restic check
restic restore latest --target /tmp/restauration --include /etc/nginx
```

## Bonnes pratiques

- Une sauvegarde **jamais restaurée** n'est pas une sauvegarde : teste une restauration chaque mois.
- Le RAID, les instantanés et la synchro cloud **ne sont pas** des sauvegardes (une suppression ou un chiffrement se recopie).
- Garde au moins une copie **hors ligne** ou immuable : c'est elle qui te sauve d'un ransomware.
- Le serveur de sauvegarde **tire** les données (pull) ; la machine sauvegardée ne doit pas pouvoir effacer ses sauvegardes.
- Chiffre les sauvegardes qui sortent du site, et range la clé ailleurs que dans la sauvegarde.
- Alerte sur l'échec **et** sur l'absence de sauvegarde (un script qui ne tourne plus ne prévient pas).
- Définis RPO (perte de données acceptable) et RTO (durée d'arrêt acceptable) avec les utilisateurs.

=== sto-samba | Samba (partages SMB sous Linux) | Partage, comptes, droits et vérifications | samba, smb, partage, cifs

`/etc/samba/smb.conf` :

```ini
[global]
   server min protocol = SMB2_10
   smb encrypt = desired
   map to guest = never
   log file = /var/log/samba/log.%m

[compta]
   path = /srv/partages/compta
   valid users = @compta
   write list = @compta-rw
   read only = yes
   create mask = 0660
   directory mask = 2770
   vfs objects = recycle
   recycle:repository = .corbeille
   recycle:keeptree = yes
```

## Commandes

```bash
testparm -s                                     # vérifier la config
sudo smbpasswd -a alice                         # mot de passe Samba (le compte Linux doit exister)
sudo smbpasswd -x alice                         # supprimer
sudo pdbedit -L -v                              # comptes Samba
sudo systemctl reload smbd
sudo smbstatus                                  # sessions et fichiers ouverts
smbclient -L //localhost -U alice               # lister les partages
sudo mount -t cifs //nas/compta /mnt/compta -o username=alice,uid=1000,vers=3.0
```

## Bonnes pratiques

- Pas d'accès invité, SMBv1 désactivé (`server min protocol`).
- Droits gérés par **groupes** Linux et `valid users = @groupe`.
- `testparm` avant chaque `reload`.
- Les droits Samba et les droits Linux (et ACL) s'additionnent : c'est le plus restrictif qui gagne.
- Active la corbeille (`vfs recycle`) : la plupart des « restaurations » demandées sont des suppressions par erreur.
- N'expose jamais le port 445 sur Internet : VPN pour l'accès distant.

=== sto-nfs | NFS | Partager un dossier entre serveurs Linux | nfs, exports, montage

## Commandes

Serveur, `/etc/exports` :

```
/srv/nfs/projets   192.168.10.0/24(rw,sync,no_subtree_check,root_squash)
/srv/nfs/iso       192.168.10.0/24(ro,sync,no_subtree_check)
```

```bash
sudo apt install nfs-kernel-server
sudo exportfs -ra                               # appliquer
sudo exportfs -v                                # voir ce qui est partagé
showmount -e nas                                # depuis un client
```

Client :

```bash
sudo apt install nfs-common
sudo mount -t nfs4 nas:/srv/nfs/projets /mnt/projets
```

```
# /etc/fstab
nas:/srv/nfs/projets  /mnt/projets  nfs4  defaults,_netdev,nofail  0  0
```

## Bonnes pratiques

- Restreins chaque export à un **réseau précis**, jamais `*`.
- Garde `root_squash` : le root du client ne doit pas être root sur le serveur.
- NFS sans Kerberos fait confiance aux UID du client : réserve-le à un réseau de confiance (VLAN serveurs).
- `_netdev,nofail` dans fstab pour ne pas bloquer le démarrage si le serveur est absent.

=== sto-raid | Niveaux de RAID | Choisir son RAID et comprendre ses limites | raid, raid1, raid5, raid6, raid10

| Niveau | Disques min. | Capacité utile | Pannes supportées | Usage |
|---|---|---|---|---|
| RAID 0 | 2 | 100 % | **0** | Performances, données jetables |
| RAID 1 | 2 | 50 % | 1 | Système, petits serveurs |
| RAID 5 | 3 | (n−1) disques | 1 | Stockage, à éviter avec de gros disques |
| RAID 6 | 4 | (n−2) disques | 2 | NAS, gros disques |
| RAID 10 | 4 | 50 % | 1 par paire | Bases de données, VM |

## Commandes

```bash
cat /proc/mdstat
sudo mdadm --detail /dev/md0
sudo mdadm --create /dev/md0 --level=6 --raid-devices=4 /dev/sd[b-e]1
echo check | sudo tee /sys/block/md0/md/sync_action      # vérification (scrub)
```

## Bonnes pratiques

- Avec des disques de plus de 4 To, préfère **RAID 6 ou 10** au RAID 5 : la reconstruction est longue et un second disque peut lâcher pendant.
- Achète des disques de lots différents, ou de dates différentes.
- Lance un scrub mensuel et surveille SMART ; remplace un disque au premier signe.
- Garde un disque de rechange sous la main.
- Et toujours : **le RAID n'est pas une sauvegarde**.
