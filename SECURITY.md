# Sécurité

## Signaler une faille

Merci de **ne pas ouvrir d'issue publique**. Utilisez « Report a vulnerability » dans l'onglet *Security* du dépôt GitHub (signalement privé), en décrivant la faille, comment la reproduire et la version concernée.

## Modèle de sécurité

- **Authentification** : comptes propres à l'application. Le compte administrateur principal est créé à l'installation ; les autres sont créés par un administrateur dans le panneau Utilisateurs. Les mots de passe vides sont refusés.
- **Mots de passe** : les mots de passe sont hachés avec scrypt et un sel par compte ; ils ne sont jamais stockés ni réaffichés. Un mot de passe temporaire aléatoire (environ 85 bits) doit être changé avant tout accès. Désactiver, supprimer, réinitialiser un compte ou changer son rôle ferme ses sessions ouvertes. Un administrateur ne peut pas se retirer ses propres droits.
- **Autorisation** : quatre rôles attribués dans le panneau Utilisateurs (Lecteur, Rédacteur, Administrateur, Tout). Seul un compte « Tout » peut créer, modifier ou supprimer un administrateur, ce qui limite les dégâts si un compte administrateur est compromis. Le rôle est vérifié côté serveur à chaque requête.
- **Sessions** : jeton aléatoire de 256 bits dans un cookie `HttpOnly` et `SameSite=Strict` (et `Secure` en HTTPS), avec une durée maximale et une expiration après inactivité.
- **Requêtes** : un en-tête obligatoire pour toute modification protège contre le CSRF. La politique de sécurité du contenu (CSP) est stricte, l'affichage dans un cadre est interdit, et le HTML brut est désactivé dans les mémos.
- **Force brute** : blocage temporaire par adresse et par identifiant.
- **Données** : mémos et images chiffrés en AES-256-GCM avec une clé de 256 bits stockée hors du dossier des données. Les écritures sont atomiques. Les sauvegardes automatiques ne contiennent pas la clé.
- **Images** : PNG, JPEG, GIF ou WebP seulement (vérification du contenu, pas seulement de l'extension), 5 Mo maximum, SVG refusé. Un mémo n'affiche que les images envoyées dans l'appli : pas de chargement depuis d'autres sites.
- **Sauvegarde réseau** : le mot de passe du partage est chiffré avec la clé de l'appli et n'est jamais renvoyé au navigateur ; seul le rôle « Tout » peut régler la sauvegarde ou l'apparence. Les connexions SMB utilisent SMB 2 ou 3, avec le chiffrement SMB 3 si le serveur l'exige. L'export lisible (.zip Markdown) est en clair : réservez le partage aux personnes autorisées.
- **Accès par domaine** : un domaine réservé aux rédacteurs ou aux admins, et ses mémos, ne sont jamais envoyés aux autres rôles ; modification, historique et restauration vérifient aussi l'accès.
- **Réseau** : accès limité aux réseaux déclarés.
- **Service** : compte système dédié sans shell, et service systemd durci (`ProtectSystem=strict`, `NoNewPrivileges`, aucune capacité). Avec Docker : utilisateur non root, système de fichiers en lecture seule, `cap_drop: ALL`.

## Limites connues

- Le **glossaire** et les fiches d'exemple livrées dans le dépôt (`app/contenu/base.json`) ne sont pas chiffrés, car c'est du contenu public. Une fois copiés au premier démarrage, les exemples sont chiffrés avec les mémos.
- La clé de données est sur le serveur. Le chiffrement protège donc les **sauvegardes et les disques volés**, pas un attaquant qui contrôle déjà le serveur. Ajoutez le chiffrement du disque (LUKS) si nécessaire.
- Une image retirée d'un mémo reste sur le disque (chiffrée) : elle n'est pas supprimée automatiquement.
- Les sessions sont gardées en mémoire : un redémarrage du service déconnecte tout le monde.
- L'appli est prévue pour un réseau interne derrière HTTPS. Ne l'exposez pas directement sur Internet.
