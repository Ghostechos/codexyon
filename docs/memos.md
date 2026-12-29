# Écrire des mémos

Les rédacteurs et les administrateurs écrivent les mémos avec **Nouveau mémo**. Le texte est en Markdown, avec un aperçu.

## Ajouter une image

Trois façons, dans la zone de texte d'un mémo :
- **coller** une capture d'écran avec `Ctrl + V` (par exemple après `Win + Maj + S` sous Windows) ;
- **glisser** une image depuis l'explorateur de fichiers ;
- cliquer sur **+ Image** et choisir un fichier.

L'image est envoyée tout de suite et une ligne `![nom](/api/images/…)` est ajoutée là où se trouve le curseur. Vous pouvez la déplacer comme du texte.

- Formats acceptés : PNG, JPEG, GIF et WebP, 5 Mo maximum par image. Les SVG sont refusés, car ils peuvent contenir du code.
- Les images sont **chiffrées sur le disque** comme les mémos (dossier `images/` des données). Elles sont comprises dans les sauvegardes et dans l'export.
- Seules les images envoyées dans l'appli s'affichent : un lien vers une image d'un autre site est ignoré, pour que personne ne puisse suivre qui lit un mémo.

## Historique

Chaque modification d'un mémo garde la version précédente. Les **20 dernières versions** sont conservées.

Sur la page d'un mémo, le bouton **Historique (N)** montre ces versions avec leur date et leur auteur :
- **Voir** affiche une ancienne version ;
- **Restaurer cette version** la remet en place. La version actuelle n'est pas perdue : elle passe dans l'historique.

L'historique est visible par les rédacteurs et les administrateurs. Les restaurations sont inscrites dans le journal d'activité.

## Télécharger, exporter, importer

- **Télécharger (.md)**, sur la page d'un mémo : le mémo en fichier Markdown, avec son titre et son résumé.
- **Exporter tous les mémos (.zip)**, dans **Paramètres**, onglet **Domaines** (administrateurs) : un dossier par domaine, un fichier par mémo, et un dossier `images/`.
- **Importer des fichiers .md**, dans « Mémos de l'équipe » (rédacteurs et administrateurs) : choisissez un domaine et jusqu'à 50 fichiers. Chaque fichier devient un mémo. Son titre est la première ligne `# Titre` si elle existe, sinon le nom du fichier.

Pour un PDF, utilisez **Imprimer** puis « Enregistrer au format PDF ».
