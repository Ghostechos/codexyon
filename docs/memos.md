# Écrire des mémos

Les rédacteurs et les administrateurs écrivent les mémos avec **Nouveau mémo**. Le texte est en Markdown, avec un aperçu.

## Créer un mémo

1. Cliquez sur **Nouveau mémo**.
2. Donnez un **titre**, choisissez le **domaine**, ajoutez des **mots-clés** (séparés par des virgules) et un **résumé** d'une ligne.
3. Choisissez un **modèle** pour démarrer : procédure pas à pas, dépannage d'un incident, script documenté, fiche d'un service ou page vide.
4. Réglez si besoin la **police** et la **taille** du texte : elles s'appliquent à tout le mémo, un échantillon montre le résultat.
5. Écrivez le contenu. La **barre de mise en forme** ajoute la syntaxe pour vous : sélectionnez du texte puis cliquez sur Gras, Titre, Liste… Les boutons **+ Bloc Bash**, **+ Bloc PowerShell**, **+ Tableau** insèrent des blocs prêts à remplir.
6. Vérifiez le rendu dans l'onglet **Aperçu**, puis **Ajouter le mémo**.

### Mettre en forme une partie du texte

Sélectionnez quelques mots, puis choisissez une **police**, une **taille** ou une **couleur** dans la barre, ou **Surligner** / **Souligner**. Dans le texte, cela s'écrit ainsi :

```text
{{rouge grande|Ne jamais redémarrer en journée}}
```

Les styles se combinent (`rouge grande`), **Effacer le style** les retire. Seuls ces styles sont acceptés : `systeme`, `serif`, `mono`, `lisible`, `petite`, `grande`, `tresgrande`, `rouge`, `orange`, `vert`, `bleu`, `violet`, `surligne`, `souligne`. Ils ne s'appliquent jamais à l'intérieur d'un bloc de code.

## Joindre un fichier (PDF, script)

Cliquez sur **+ Fichier (PDF, script)**, ou glissez le fichier dans la zone de texte. Plutôt que de coller un long script dans le mémo, joignez-le : il s'affiche proprement dans **Fichiers joints**, en bas du mémo.

- Formats : PDF, scripts (`.sh`, `.bash`, `.ps1`, `.bat`, `.py`…) et fichiers texte (`.conf`, `.cfg`, `.ini`, `.yml`, `.json`, `.txt`, `.log`, `.md`…), 10 Mo maximum. Un faux PDF ou un exécutable est refusé.
- Dans la fiche : **Aperçu** affiche le PDF dans la page, **Voir le contenu** déplie le script avec un bouton Copier, **Télécharger** récupère le fichier.
- Le texte des scripts et des PDF est **trouvé par la recherche** (un PDF scanné, sans texte, ne l'est pas).
- Joindre de nouveau un fichier du même nom **remplace** l'ancien dans le mémo.
- Les fichiers sont chiffrés sur le disque (dossier `fichiers/` des données) et partent dans l'export `.zip`. Les administrateurs les retrouvent dans **Paramètres > Fichiers**, où ils peuvent supprimer ceux qui ne servent plus.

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
