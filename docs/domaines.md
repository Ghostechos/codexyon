# Gérer les domaines

Les domaines sont les rubriques du menu : chaque mémo est rangé dans un domaine.

## Le contenu d'exemple

Au **premier démarrage**, l'appli installe 4 domaines (Bien démarrer, Linux, Réseau, Cybersécurité) et 6 fiches d'exemple. Ils sont copiés dans les données de l'appli comme des domaines et des mémos ordinaires :
- l'administrateur peut tout **modifier** (nom, couleur, texte) ou tout **supprimer** ;
- une fiche ou un domaine supprimé **ne revient pas**, même après une mise à jour ;
- les fiches d'exemple portent le badge « Exemple » et n'apparaissent pas dans « Mémos de l'équipe ». Une fois modifiée par l'équipe, une fiche perd ce badge.

## Le panneau Domaines

Il est réservé aux **administrateurs** : menu de gauche, **Paramètres**, onglet **Domaines**.

- **Créer** : un nom (par exemple « Sauvegardes »), une courte description et une couleur, puis **Créer le domaine**. Il apparaît tout de suite dans le menu, même vide.
- **Modifier** : changer le nom, la description, la couleur ou l'accès.
- **Visible par** : qui voit le domaine et ses mémos.
  - **Tout le monde** (par défaut) ;
  - **Rédacteurs et administrateurs** : les lecteurs ne le voient pas du tout ;
  - **Administrateurs seulement** : pour les procédures sensibles (comptes à privilèges, incidents).

  Un petit cadenas l'indique dans le menu. Le serveur vérifie l'accès à chaque requête : un domaine caché n'est même pas envoyé au navigateur.
- **Exporter tous les mémos (.zip)** : un dossier par domaine, un fichier `.md` par mémo, et les images. Utile pour archiver ou changer d'outil.
- **Supprimer** :
  - un domaine vide est supprimé tout de suite ;
  - un domaine qui contient des mémos demande une confirmation, puis est supprimé **avec ses mémos**, pour tout le monde. Pour garder des mémos, déplacez-les d'abord dans un autre domaine (bouton **Modifier** du mémo).

Les rédacteurs peuvent aussi créer un domaine au moment d'écrire un mémo (choix « + Nouveau domaine… » dans le formulaire).

## Les fiches et mémos

- Les **rédacteurs** modifient n'importe quel mémo, y compris les fiches d'exemple. Ils ne suppriment que les leurs.
- Les **administrateurs** modifient et suppriment tout.

Toutes ces actions sont inscrites dans le **journal d'activité**. En cas d'erreur, les 20 versions précédentes des mémos sont gardées sur le serveur (voir [exploitation.md](exploitation.md)).
