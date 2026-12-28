=== met-depannage | Méthode de dépannage | Une démarche en 7 étapes qui marche pour tout | dépannage, troubleshooting, méthode

## Les étapes

1. **Définir le problème** : qui, quoi, depuis quand, partout ou à un seul endroit ? Fais reproduire.
2. **Qu'est-ce qui a changé ?** Mise à jour, config, matériel, mot de passe expiré, certificat… C'est la cause dans la majorité des cas.
3. **Hypothèses** : liste les causes possibles, de la plus probable à la moins probable.
4. **Tester** une hypothèse à la fois, du plus simple au plus compliqué (couches OSI de bas en haut).
5. **Corriger**, en ayant prévu un retour arrière.
6. **Vérifier** avec l'utilisateur que c'est vraiment réglé, et que rien d'autre n'est cassé.
7. **Documenter** : symptôme, cause, solution. La prochaine fois, ça prendra 2 minutes.

## Commandes

```bash
journalctl -p err --since today         # ce qui a crié aujourd'hui
last -x | head ; grep -i "install\|upgrade" /var/log/dpkg.log | tail -20   # redémarrages et installations récentes
```

```powershell
Get-WinEvent -FilterHashtable @{LogName='System'; Level=1,2; StartTime=(Get-Date).AddDays(-1)}
Get-HotFix | Sort-Object InstalledOn -Descending | Select-Object -First 5
```

## Bonnes pratiques

- **Un seul changement à la fois** : sinon tu ne sais pas lequel a réglé (ou aggravé) le problème.
- Lis le message d'erreur **en entier**, puis cherche-le mot pour mot.
- Note ce que tu fais pendant que tu le fais.
- Si ça dure plus d'une heure sans avancer, demande un deuxième avis : un regard neuf voit ce qu'on ne voit plus.
- Le redémarrage peut régler le symptôme, pas la cause : cherche quand même pourquoi.

=== met-changement | Gestion des changements | Préparer, faire et pouvoir annuler une intervention | changement, intervention, rollback, maintenance

## Fiche d'intervention type

```
Intervention : mise à jour de srv-web01 (Debian 12 → 13)
Date / créneau : jeudi 22 h – 23 h
Impact attendu : site intranet coupé environ 15 minutes
Prévenus : utilisateurs (mail J-3), astreinte
Avant :
  - instantané de la VM + sauvegarde vérifiée
  - copie de /etc
Étapes :
  1. ...
  2. ...
Tests de validation : page d'accueil, connexion, envoi de formulaire
Retour arrière : restauration de l'instantané (10 min) si un test échoue après 23 h
Résultat : ...
```

## Bonnes pratiques

- **Toujours un plan de retour arrière**, et un moment décidé à l'avance où on l'applique.
- Intervention risquée = créneau hors production, utilisateurs prévenus.
- Pas de changement le vendredi soir ni avant des congés, sauf urgence de sécurité.
- Teste d'abord sur une machine de test ou un clone.
- Après le changement : vérification, mise à jour de la documentation, message de fin.

=== met-mise-en-service | Mise en service d'un serveur | Liste de contrôle avant la production | checklist, serveur, production

## Liste de contrôle

- [ ] Nom et IP fixe documentés, enregistrement DNS (A et PTR).
- [ ] Système à jour, mises à jour de sécurité automatiques.
- [ ] Heure synchronisée (NTP) et bon fuseau horaire.
- [ ] Comptes nominatifs, sudo / admin limité, root SSH désactivé, clés SSH.
- [ ] Pare-feu actif, seuls les ports nécessaires ouverts.
- [ ] Antivirus / EDR et agent SIEM (Wazuh) installés.
- [ ] Journaux envoyés vers le serveur central.
- [ ] Supervision : disponibilité, disque, CPU, RAM, services, certificats.
- [ ] Sauvegarde planifiée **et une restauration testée**.
- [ ] Inventaire mis à jour (rôle, propriétaire, contacts, garantie).
- [ ] Documentation : rôle, accès, dépendances, procédure de redémarrage.

## Commandes

```bash
timedatectl ; hostnamectl ; ip -br a
ss -tulpn ; sudo ufw status
systemctl --failed
df -h ; free -h
```

## Bonnes pratiques

- Un serveur n'est **pas en production** tant que la liste n'est pas cochée en entier.
- Garde cette liste en modèle et coche-la pour chaque serveur.
- Automatise ce qui peut l'être (Ansible, scripts) : même résultat à chaque fois.

=== met-documentation | Bien documenter | Ce qu'on documente et comment l'écrire | documentation, wiki, procédure

## Ce qu'il faut documenter

- **Inventaire** : matériel, VM, logiciels, licences, garanties.
- **Schémas** : réseau (physique et logique), flux, VLAN, plan d'adressage IP.
- **Procédures** : installation, mise à jour, redémarrage, restauration, départ / arrivée d'un salarié.
- **Incidents** : symptôme, cause, solution, durée.
- **Contacts** : fournisseurs, support, astreinte, numéros de contrat.

## Modèle de procédure

```
Titre : Restaurer un fichier d'un partage
But : ...
Qui peut le faire : ...
Prérequis : accès à ..., droits ...
Étapes :
  1. ...
Vérification : ...
Dernière mise à jour : date, auteur
```

## Bonnes pratiques

- Écris pour quelqu'un qui découvre, un jour de panne, à 3 h du matin.
- Une procédure = une tâche, avec des étapes numérotées et la commande exacte.
- Date et auteur sur chaque page ; relis les procédures critiques deux fois par an.
- **Aucun mot de passe** dans la documentation : un lien vers le gestionnaire de mots de passe.
- Garde une copie hors ligne des procédures de reprise : le wiki peut être en panne avec le reste.
