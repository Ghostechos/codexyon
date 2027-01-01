# Journal des versions

## 1.1.0 — 2026-12-31

- Barre de mise en forme dans l'éditeur : gras, italique, titres, listes, citation, code, lien (raccourcis `Ctrl + B`, `Ctrl + I`, `Ctrl + K`), et police, taille, couleur, surlignage ou soulignement d'une partie du texte. Seuls des styles connus sont acceptés : le HTML reste désactivé.
- Police et taille du texte au choix pour chaque mémo.
- Modèles de mémo : procédure pas à pas, dépannage d'un incident, script documenté, fiche d'un service, page vide.
- Fichiers joints (PDF, scripts, fichiers de configuration, 10 Mo maximum), chiffrés sur le disque, regroupés en bas du mémo, avec aperçu du PDF et contenu du script repliable. Un même fichier joint deux fois n'apparaît qu'une fois, et joindre un fichier du même nom remplace l'ancien.
- Le texte des fichiers joints (scripts, et PDF grâce à `pypdf`) est trouvé par la recherche.
- Paramètres > Fichiers : liste des fichiers joints et des images, mémos qui les utilisent, suppression des fichiers inutilisés. Les fichiers partent aussi dans l'export `.zip`.
- Navigation : domaine surligné dans le menu, position « Fiche 3 sur 10 », fiche précédente et suivante, autres domaines en bas de page, bouton pour remonter.
- Plus rapide : la page et les données ne sont plus retéléchargées si rien n'a changé (ETag), polices préchargées.
- Sécurité : derrière un proxy de confiance, l'adresse du visiteur est lue à droite de `X-Forwarded-For`, où elle ne peut pas être inventée.
- L'installeur marche aussi après un `su` sans tiret (`useradd` introuvable).

## 1.0.0 — 2026-12-28

Première version publique.

- Nom, initiale et couleur de l'application configurables.
- Comptes propres à l'application : un compte administrateur principal créé à l'installation, puis un panneau Utilisateurs pour créer les comptes (mot de passe temporaire à changer à la première connexion), changer leur rôle, les désactiver, les réinitialiser et les supprimer.
- Rôles Lecteur, Rédacteur, Administrateur et Tout (tous les droits ; seul rôle qui gère les comptes administrateurs). Le compte principal a le rôle Tout.
- Mémos d'équipe avec auteur et dernier modificateur, chiffrés sur le disque (AES-256-GCM), avec 20 versions conservées.
- Journal d'audit (fichier, journal du service, page administrateur).
- Images dans les mémos (coller, glisser, choisir), chiffrées sur le disque.
- Historique de 20 versions par mémo, avec restauration.
- Domaines à accès restreint : tout le monde, rédacteurs et admins, ou admins seulement.
- Export de tous les mémos en `.zip`, téléchargement d'un mémo en `.md`, import de fichiers Markdown.
- Menu Paramètres avec des onglets : Apparence (nom et couleur modifiables dans l'interface), Utilisateurs, Domaines, Sauvegarde, Journal.
- Sauvegarde chaque nuit vers un partage Windows ou Samba (SMB), avec test de connexion, export lisible et/ou sauvegarde complète chiffrée, rotation sur N jours.
- Sauvegarde locale facultative proposée à l'installation (non par défaut), avec la commande `codexyon-restaurer`.
- Panneau Domaines : créer, renommer, changer la couleur et supprimer les domaines (avec ou sans leurs mémos).
- Contenu d'exemple copié une seule fois au premier démarrage : domaines et fiches se modifient et se suppriment comme le reste.
- Départ de zéro : 4 domaines et 6 fiches de démonstration, glossaire de 11 termes. Recherche `Ctrl + K`, version téléphone installable.
- Un seul script d'installation, au choix : service Linux (systemd durci) ou Docker (installé si besoin). Port libre proposé, port occupé refusé, changement à la mise à jour, options `--mode` et `--port`, arborescence de l'installation affichée à la fin. Python 3.11 installé automatiquement si le système a une version plus ancienne.

## Prévu

- Stockage PostgreSQL pour les grosses équipes.
- Changement automatisé de la clé de données.
