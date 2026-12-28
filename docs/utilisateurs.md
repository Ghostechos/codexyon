# Gérer les utilisateurs

Les comptes sont propres à l'application : rien à relier, aucun annuaire à configurer.

| Type | Créé où | Rôle |
|---|---|---|
| **Compte administrateur principal** (`admin` par défaut) | À l'installation | Toujours administrateur |
| **Comptes des utilisateurs** | Panneau **Utilisateurs** | Choisi par l'administrateur |

## Le panneau Utilisateurs

Il est réservé aux **administrateurs** : menu de gauche, puis **Utilisateurs**.

**Créer un compte**
1. Saisis le nom complet. L'identifiant est proposé automatiquement (`prenom.nom`) et reste modifiable.
2. Choisis le rôle :
   - **Lecteur** : consulte les fiches et les mémos ;
   - **Rédacteur** : peut aussi écrire des mémos, et supprimer les siens ;
   - **Administrateur** : peut tout faire, gérer les comptes et voir le journal.
3. Clique sur **Créer le compte**. Un **mot de passe temporaire** s'affiche **une seule fois**. Copie-le et transmets-le par un canal sûr : en main propre, par SMS, ou dans un message séparé de l'identifiant.
4. À sa première connexion, la personne doit choisir son propre mot de passe (12 caractères minimum) avant d'accéder à quoi que ce soit.

**Ensuite, pour chaque compte**
- **Rôle** : à changer dans la liste déroulante. La modification s'applique tout de suite : la personne est déconnectée et retrouve son nouveau rôle en se reconnectant.
- **Désactiver** : bloque le compte et coupe ses sessions ouvertes, sans rien supprimer. **Réactiver** le rétablit.
- **Nouveau mot de passe** : en cas d'oubli. Génère un nouveau mot de passe temporaire ; l'ancien ne marche plus.
- **Supprimer** : supprime le compte. Ses mémos restent, avec son nom comme auteur.

Garde-fous : un administrateur ne peut pas retirer son propre rôle, ni désactiver ou supprimer son propre compte. L'identifiant du compte administrateur principal est réservé.

Tout est inscrit dans le **journal d'activité** : création, modification, réinitialisation, suppression et changement de mot de passe.

## Bon à savoir

- Chaque utilisateur peut changer son mot de passe lui-même : menu, puis **Changer mon mot de passe**.
- Conseil : crée un compte administrateur nominatif pour chaque responsable, et garde le compte administrateur principal pour les dépannages.
- Le mot de passe du compte administrateur principal se change sur le serveur : voir [installation.md](installation.md#compte-administrateur-principal).
- Les comptes sont dans `/var/lib/codexyon/utilisateurs.json` (et `admin.json` pour le compte principal), avec les mots de passe hachés (scrypt). Ces fichiers font partie des sauvegardes.
