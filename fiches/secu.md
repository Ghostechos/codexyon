=== secu-durcissement | Durcir un serveur | La liste de contrôle minimale avant la mise en production | durcissement, ssh, pare-feu, mises à jour, checklist

## Liste de contrôle

- [ ] Système à jour, et mises à jour de sécurité automatiques activées
- [ ] Connexion SSH par clé, mot de passe et connexion root désactivés
- [ ] Pare-feu actif : seuls les ports nécessaires sont ouverts
- [ ] Comptes inutiles supprimés, un compte nominatif par administrateur
- [ ] Journaux envoyés vers un serveur central (SIEM)
- [ ] Sauvegarde en place **et** restauration testée

## Commandes

```bash
sudo apt update && sudo apt full-upgrade
sudo apt install unattended-upgrades
sudo ufw default deny incoming && sudo ufw allow 22/tcp && sudo ufw enable
sudo sshd -T | grep -Ei "passwordauthentication|permitrootlogin"
```

## Bonnes pratiques

- Gardez une session SSH ouverte pendant que vous modifiez la configuration SSH ou le pare-feu.
- Une sauvegarde qui n'a jamais été restaurée n'est pas une sauvegarde.
