=== linux-essentiels | Commandes essentielles | Se déplacer, lire et chercher dans les fichiers | fichiers, navigation, find, grep

Les commandes de base pour travailler sur un serveur Linux.

## Commandes

```bash
pwd                          # où suis-je ?
ls -lah                      # liste détaillée, fichiers cachés compris
cp -a source/ dest/          # copie en gardant droits et dates
less fichier                 # lire page par page (q pour quitter)
tail -f /var/log/syslog      # suivre un journal en direct
grep -rni "erreur" /var/log/ # chercher un mot partout, sans tenir compte de la casse
df -h                        # place libre sur les disques
```

## Bonnes pratiques

- Avant un `rm -r`, lancez un `ls` sur le même chemin pour voir ce qui sera supprimé.
- Copiez un fichier de configuration avant de le modifier : `cp fichier.conf fichier.conf.$(date +%F)`.

=== linux-services | Gérer un service | Démarrer, arrêter et lire les journaux avec systemd | systemd, systemctl, journalctl, service

## Commandes

```bash
systemctl status nginx              # état du service
sudo systemctl restart nginx        # redémarrer
sudo systemctl enable --now nginx   # démarrer maintenant et au démarrage du serveur
journalctl -u nginx -n 50           # les 50 dernières lignes de son journal
journalctl -u nginx -f              # suivre le journal en direct
systemctl --failed                  # les services en échec
```

## Bonnes pratiques

- Vérifiez la configuration avant de redémarrer quand c'est possible (`nginx -t`, `apachectl configtest`).
- Après un redémarrage, contrôlez toujours `systemctl status` et le journal.
