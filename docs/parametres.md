# Paramètres

Menu de gauche, **Paramètres**. Les onglets visibles dépendent du rôle :

| Onglet | Administrateur | Tout |
|---|:---:|:---:|
| Apparence | | ✔ |
| Utilisateurs (voir [utilisateurs.md](utilisateurs.md)) | ✔ | ✔ |
| Domaines (voir [domaines.md](domaines.md)) | ✔ | ✔ |
| Sauvegarde | | ✔ |
| Journal | ✔ | ✔ |

## Apparence

- **Nom de l'application** (2 à 40 caractères). Il s'affiche dans l'onglet du navigateur, sur la page de connexion et sous l'icône de l'appli installée sur téléphone. Sa première lettre sert de logo.
- **Couleur du thème** : une des couleurs proposées, ou n'importe quelle couleur avec le dernier carré.

L'aperçu change en direct. Après **Enregistrer**, la page se recharge pour tout le monde à la prochaine visite. Ces réglages remplacent ceux de `config.json` (`nom`, `couleur`), qui ne servent plus qu'au premier démarrage.

## Sauvegarde vers un partage Windows ou Samba

Chaque nuit, l'appli copie ses données sur un autre serveur, par le partage de fichiers Windows (SMB 2 ou 3). Ça marche avec un serveur Windows, un NAS (Synology, QNAP…) ou un serveur Linux avec Samba.

**Destination**
- **Chemin réseau** : `\\serveur\partage\dossier`, par exemple `\\192.168.1.20\Sauvegardes\documentation` ou `\\srv-fichiers\Sauvegardes\doc`. Le dossier est créé s'il n'existe pas. Pour un port différent de 445 : `\\serveur:4445\partage\dossier`.
- **Identifiant**, **Domaine** (facultatif, pour un compte Active Directory : `ENTREPRISE`) et **Mot de passe** du compte qui écrit sur le partage.
- **Tester la connexion** : se connecte, écrit un petit fichier puis le supprime. Le message dit ce qui ne va pas : mot de passe refusé, partage introuvable, droits insuffisants, serveur injoignable…

**Contenu**
- **Domaines et mémos lisibles** : un `.zip` avec un dossier par domaine, un fichier Markdown par mémo et les images. Lisible sans l'appli, même si le serveur est en panne. Attention : toute personne qui a accès au partage peut le lire.
- **Sauvegarde complète chiffrée** : le dossier des données tel quel (mémos, images, comptes, journal, réglages). Il sert à restaurer l'appli à l'identique, et reste illisible sans la clé de chiffrement du serveur.

**Fréquence** : une fois par jour, à l'heure choisie. Les fichiers de plus de N jours sont supprimés du partage. Seuls les fichiers créés par l'appli sont concernés : ceux qu'elle reconnaît à leur nom (`nom-de-l-appli-AAAA-MM-JJ_HHMMSS-memos.zip` ou `…-complete.tar.gz`).

Cochez **Activer la sauvegarde automatique**, puis **Enregistrer**. **Sauvegarder maintenant** lance une sauvegarde tout de suite. Le résultat de la dernière sauvegarde s'affiche en haut de l'onglet, et chaque sauvegarde, réussie ou ratée, est inscrite dans le journal.

### Bonnes pratiques

- Créez un **compte dédié** (par exemple `svc-sauvegarde-doc`) qui n'a le droit d'écrire que dans ce dossier.
- Le mot de passe est **chiffré** sur le serveur avec la clé de l'appli, et il n'est jamais réaffiché ni renvoyé au navigateur.
- Le serveur de l'appli doit pouvoir joindre le partage sur le port **445** (pare-feu).
- La sauvegarde complète ne contient pas la clé de chiffrement. Gardez une copie de la clé dans votre coffre de mots de passe (voir [exploitation.md](exploitation.md)).

### Restaurer depuis le partage

1. Copiez l'archive `…-complete.tar.gz` sur le serveur de l'appli.
2. Lancez `sudo codexyon-restaurer /chemin/vers/l-archive.tar.gz`. La commande est installée avec la sauvegarde locale : relancez `install.sh` en l'activant si besoin.

À défaut, restaurez à la main : arrêtez l'appli, remplacez le contenu du dossier des données par le dossier `data/` de l'archive, rendez-le au compte du service (`codexyon`, ou `10001` en Docker), puis redémarrez.
