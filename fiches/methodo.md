=== bienvenue | Bienvenue | À lire en premier : comment l'appli est organisée | démarrage, aide, domaines, mémos

Cette appli rassemble la documentation technique de l'équipe. Elle démarre presque vide : ces quelques fiches de démonstration montrent à quoi ressemble une fiche. Le reste, c'est votre équipe qui l'écrit.

## Ce qu'on y trouve

| Élément | À quoi ça sert |
|---|---|
| **Domaines** | Les grandes rubriques (Linux, Réseau…). Les administrateurs les créent dans **Paramètres**, onglet **Domaines** |
| **Mémos** | Les procédures de l'équipe, rangées dans un domaine. Les rédacteurs les écrivent avec **Nouveau mémo** |
| **Glossaire** | Les sigles et termes techniques, avec un lien vers la fiche qui en parle |
| **Recherche** | `Ctrl + K` cherche dans les titres, les commandes et le texte |

## Pour démarrer

1. Un administrateur crée les comptes de l'équipe dans **Paramètres**, onglet **Utilisateurs**.
2. Il crée les domaines dont l'équipe a besoin dans l'onglet **Domaines**, et renomme ou supprime ces domaines d'exemple s'ils ne servent pas.
3. Les rédacteurs écrivent les premiers mémos : une procédure qu'on refait souvent, un dépannage qui a pris du temps, la liste des serveurs.

## Bonnes pratiques

- Un mémo = un sujet. Mieux vaut trois mémos courts qu'un long document fourre-tout.
- Mettez les commandes dans des blocs de code : elles auront un bouton **Copier**.
- Relisez et mettez à jour un mémo quand la procédure change, plutôt que d'en créer un nouveau.

=== bien-ecrire | Écrire un bon mémo | Le modèle à suivre pour qu'une procédure serve vraiment | modèle, rédaction, procédure

Un bon mémo permet à un collègue de refaire l'opération sans vous appeler.

## Le modèle

```markdown
## Contexte
Pourquoi et quand on fait cette opération.

## Commandes
Les commandes, dans l'ordre, prêtes à copier.

## Vérification
Comment savoir que ça a marché.

## Retour arrière
Comment annuler si ça se passe mal.
```

## Bonnes pratiques

- Écrivez pour quelqu'un qui découvre le sujet : pas d'abréviation sans explication.
- Ne mettez **jamais** de mot de passe dans un mémo. Indiquez plutôt où le trouver (coffre de mots de passe).
- Notez la date et la version du logiciel quand la procédure en dépend.
