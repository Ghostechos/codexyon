# Journal des versions

## 1.0.0 — 2026-12-28

Première version publique.

- Nom, initiale et couleur de l'application configurables.
- Comptes propres à l'application : un compte administrateur principal créé à l'installation, puis un panneau Utilisateurs pour créer les comptes (mot de passe temporaire à changer à la première connexion), changer leur rôle, les désactiver, les réinitialiser et les supprimer.
- Rôles lecteur, rédacteur et administrateur.
- Mémos d'équipe avec auteur et dernier modificateur, chiffrés sur le disque (AES-256-GCM), avec 20 versions conservées.
- Journal d'audit (fichier, journal du service, page administrateur).
- Panneau Domaines : créer, renommer, changer la couleur et supprimer les domaines (avec ou sans leurs mémos).
- Contenu d'exemple copié une seule fois au premier démarrage : domaines et fiches se modifient et se suppriment comme le reste.
- Départ de zéro : 4 domaines et 6 fiches de démonstration, glossaire de 11 termes. Recherche `Ctrl + K`, version téléphone installable.
- Un seul script d'installation, au choix : service Linux (systemd durci) ou Docker (installé si besoin). Port libre proposé, port occupé refusé, changement à la mise à jour, options `--mode` et `--port`, arborescence de l'installation affichée à la fin. Python 3.11 installé automatiquement si le système a une version plus ancienne.

## Prévu

- Stockage PostgreSQL pour les grosses équipes.
- Changement automatisé de la clé de données.
- Historique des versions d'un mémo dans l'interface.
