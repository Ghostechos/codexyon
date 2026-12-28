=== win-powershell | PowerShell essentiel | Aide, objets, filtres, services et administration à distance | powershell, cmdlet, remoting

PowerShell manipule des **objets**, pas du texte : on filtre et on sélectionne des propriétés.

## Commandes

```powershell
Get-Help Get-Service -Examples          # exemples d'une commande
Get-Command *firewall*                  # trouver une commande
Get-Service | Get-Member                # propriétés et méthodes d'un objet
$PSVersionTable                         # version de PowerShell
```

```powershell
Get-Service | Where-Object Status -eq 'Running' | Select-Object Name, StartType
Get-Process | Sort-Object CPU -Descending | Select-Object -First 10
Get-ChildItem C:\Logs -Recurse -Filter *.log | Where-Object LastWriteTime -lt (Get-Date).AddDays(-30)
Get-Content C:\Logs\app.log -Tail 50 -Wait          # équivalent de tail -f
Select-String -Path C:\Logs\*.log -Pattern "erreur"  # équivalent de grep
Get-Service | Export-Csv services.csv -NoTypeInformation -Encoding UTF8
```

```powershell
Restart-Service Spooler
Set-Service -Name wuauserv -StartupType Manual
Get-NetIPConfiguration
Test-NetConnection srv01 -Port 443                  # ping + test de port
Get-ComputerInfo | Select-Object OsName, OsVersion, CsName
```

À distance (WinRM) :

```powershell
Enable-PSRemoting -Force                            # sur la machine cible
Enter-PSSession -ComputerName srv01                 # session interactive
Invoke-Command -ComputerName srv01, srv02 -ScriptBlock { Get-Service Spooler }
```

## Bonnes pratiques

- Ajoute `-WhatIf` aux commandes qui modifient ou suppriment pour voir ce qui se passerait, puis `-Confirm` si besoin.
- Garde `Set-ExecutionPolicy RemoteSigned` (pas `Unrestricted`) et signe les scripts en entreprise.
- Utilise les noms complets (`Where-Object`, pas `?`) dans les scripts : plus lisible pour les autres.
- Active la journalisation PowerShell (Script Block Logging) par GPO : précieux en cas d'incident.
- Installe PowerShell 7 à côté de Windows PowerShell 5.1 pour les nouveaux scripts.

=== win-ad | Active Directory | Utilisateurs, groupes, ordinateurs et santé de l'annuaire | active directory, ad, utilisateurs, groupes

## Commandes

```powershell
Import-Module ActiveDirectory           # RSAT sur un poste, natif sur un DC
Get-ADUser jdupont -Properties *        # toutes les infos d'un compte
Get-ADUser -Filter "Enabled -eq 'False'"
Search-ADAccount -LockedOut             # comptes verrouillés
Unlock-ADAccount jdupont
Set-ADAccountPassword jdupont -Reset -NewPassword (Read-Host -AsSecureString "Mot de passe")
Set-ADUser jdupont -ChangePasswordAtLogon $true
```

```powershell
New-ADUser -Name "Jean Dupont" -SamAccountName jdupont `
  -UserPrincipalName jdupont@corp.local -Path "OU=Utilisateurs,OU=Siege,DC=corp,DC=local" `
  -AccountPassword (Read-Host -AsSecureString "Mot de passe") -Enabled $true

Add-ADGroupMember -Identity "GG_Compta" -Members jdupont
Get-ADGroupMember "Admins du domaine" -Recursive
Get-ADPrincipalGroupMembership jdupont | Select-Object Name
```

```powershell
# Comptes inactifs depuis 90 jours
Search-ADAccount -AccountInactive -TimeSpan 90.00:00:00 -UsersOnly
Get-ADComputer -Filter * -Properties LastLogonDate | Sort-Object LastLogonDate
```

Santé de l'annuaire :

```powershell
dcdiag /v
repadmin /replsummary
repadmin /showrepl
netdom query fsmo                       # qui détient les rôles FSMO
Get-ADDomainController -Filter *
```

## Bonnes pratiques

- **Modèle AGDLP** : comptes → groupes globaux (GG_) → groupes de domaine local (DL_) → droits sur la ressource.
- Admins avec **deux comptes** : un compte normal au quotidien, un compte admin séparé uniquement pour administrer.
- Le groupe « Admins du domaine » doit rester presque vide ; personne ne surfe avec.
- Au moins **deux contrôleurs de domaine**, et une sauvegarde de l'état système testée.
- Active la **corbeille AD** (`Enable-ADOptionalFeature 'Recycle Bin Feature' -Scope ForestOrConfigurationSet -Target corp.local`).
- Déploie **LAPS** pour que chaque poste ait un mot de passe administrateur local unique.
- Désactive et déplace les comptes des partants dans une OU dédiée plutôt que de les supprimer tout de suite.

=== win-gpo | Stratégies de groupe (GPO) | Créer, lier, appliquer et diagnostiquer les GPO | gpo, stratégies, gpresult

## Commandes

```powershell
gpupdate /force                                 # appliquer tout de suite
gpresult /r                                     # GPO appliquées (résumé)
gpresult /h C:\Temp\gpo.html                    # rapport complet en HTML
Get-GPO -All | Select-Object DisplayName, GpoStatus
New-GPO -Name "Sec - Ecran de veille" | New-GPLink -Target "OU=Postes,DC=corp,DC=local"
Backup-GPO -All -Path C:\Sauvegardes\GPO
Get-GPResultantSetOfPolicy -ReportType Html -Path C:\Temp\rsop.html
```

Ordre d'application : **L**ocal → **S**ite → **D**omaine → **OU** (LSDOU). La dernière appliquée gagne, sauf « Appliqué » (Enforced).

## Bonnes pratiques

- Une GPO = un sujet, avec un nom clair (`Sec - Pare-feu postes`, `Conf - Imprimantes compta`).
- Ne modifie pas la « Default Domain Policy » sauf pour la politique de mots de passe du domaine.
- Teste sur une OU de test avant de lier à toute l'entreprise.
- Sépare les GPO ordinateurs et utilisateurs, et désactive la partie inutilisée (application plus rapide).
- Sauvegarde les GPO (`Backup-GPO`) avant chaque grosse modification.
- Utilise les modèles de sécurité Microsoft (Security Baselines) comme point de départ.

=== win-dns-dhcp | DNS et DHCP Windows Server | Zones, enregistrements, étendues et réservations | dns, dhcp, windows server

## Commandes

```powershell
Get-DnsServerZone
Get-DnsServerResourceRecord -ZoneName corp.local -Name srv01
Add-DnsServerResourceRecordA -ZoneName corp.local -Name intranet -IPv4Address 192.168.10.50
Add-DnsServerResourceRecordCName -ZoneName corp.local -Name www -HostNameAlias intranet.corp.local
Clear-DnsServerCache
Resolve-DnsName intranet.corp.local -Server 192.168.10.5
ipconfig /flushdns ; ipconfig /registerdns     # côté client
```

```powershell
Get-DhcpServerv4Scope
Get-DhcpServerv4Lease -ScopeId 192.168.10.0
Add-DhcpServerv4Reservation -ScopeId 192.168.10.0 -IPAddress 192.168.10.30 `
  -ClientId "AA-BB-CC-DD-EE-FF" -Description "Imprimante accueil"
Set-DhcpServerv4OptionValue -ScopeId 192.168.10.0 -Router 192.168.10.1 -DnsServer 192.168.10.5
Add-DhcpServerInDC -DnsName dhcp01.corp.local -IPAddress 192.168.10.6    # autoriser le serveur
```

## Bonnes pratiques

- Les postes du domaine doivent utiliser **uniquement les DNS de l'AD** ; les DNS publics vont dans les redirecteurs du serveur.
- Deux serveurs DNS minimum, zones intégrées à l'AD.
- DHCP en **basculement** (failover) entre deux serveurs.
- Réservations pour imprimantes et équipements ; IP fixes hors plage pour les serveurs.
- Active le nettoyage (scavenging) DNS pour supprimer les vieux enregistrements, avec prudence.

=== win-partages | Partages et droits NTFS | Partages SMB, icacls et droits effectifs | ntfs, smb, partages, icacls

## Commandes

```powershell
Get-SmbShare
New-SmbShare -Name Compta -Path D:\Partages\Compta -FullAccess "CORP\DL_Compta_RW" -ReadAccess "CORP\DL_Compta_RO"
Get-SmbSession ; Get-SmbOpenFile        # qui est connecté, quels fichiers sont ouverts
```

```powershell
icacls D:\Partages\Compta                                  # voir les droits
icacls D:\Partages\Compta /grant "CORP\DL_Compta_RW:(OI)(CI)M"   # modification, héritée
icacls D:\Partages\Compta /grant "CORP\DL_Compta_RO:(OI)(CI)RX"  # lecture
icacls D:\Partages\Compta /inheritance:d                   # couper l'héritage en copiant les droits
icacls D:\Partages /save droits.txt /t                     # sauvegarder les ACL
icacls D:\ /restore droits.txt
```

`(OI)` = hérité par les fichiers, `(CI)` = hérité par les dossiers, `M` = modification, `RX` = lecture et exécution, `F` = contrôle total.

## Bonnes pratiques

- Droits de **partage** larges (Utilisateurs authentifiés : modifier), droits **NTFS** précis : c'est le plus restrictif des deux qui s'applique.
- Des groupes, jamais des utilisateurs, dans les ACL.
- Évite « Contrôle total » pour les utilisateurs : ils pourraient changer les droits eux-mêmes.
- Active l'énumération basée sur l'accès (ABE) : chacun ne voit que les dossiers qu'il peut ouvrir.
- Active les clichés instantanés (Shadow Copies) sur les volumes de partage.
- Désactive **SMBv1** : `Set-SmbServerConfiguration -EnableSMB1Protocol $false`.

=== win-depannage | Dépannage Windows | Réparer le système, lire les journaux, réseau et démarrage | sfc, dism, chkdsk, observateur, netsh

## Commandes

```powershell
sfc /scannow                                    # réparer les fichiers système
DISM /Online /Cleanup-Image /RestoreHealth      # réparer l'image Windows (avant sfc si sfc échoue)
chkdsk C: /scan                                 # vérifier le disque en ligne
chkdsk C: /f /r                                 # réparer (au redémarrage)
```

```powershell
eventvwr.msc                                    # Observateur d'événements
Get-WinEvent -FilterHashtable @{LogName='System'; Level=2} -MaxEvents 50   # erreurs (Level 2)
Get-WinEvent -FilterHashtable @{LogName='System'; Id=41,6008}   # arrêts brutaux
Get-WinEvent -FilterHashtable @{LogName='Application'; Level=2; StartTime=(Get-Date).AddDays(-1)}
```

```powershell
ipconfig /all
ipconfig /release ; ipconfig /renew
netsh winsock reset ; netsh int ip reset        # réinitialiser la pile réseau (redémarrage)
Test-NetConnection 8.8.8.8 ; Test-NetConnection google.fr -Port 443
netstat -abno                                   # connexions + programme (admin)
Get-NetTCPConnection -State Listen | Sort-Object LocalPort
```

```powershell
msinfo32 ; resmon ; perfmon /report             # infos système, ressources, rapport de performances
powercfg /batteryreport                         # santé batterie (portable)
bcdedit /enum                                   # configuration de démarrage
shutdown /r /o /t 0                             # redémarrer vers les options avancées
Get-HotFix | Sort-Object InstalledOn -Descending | Select-Object -First 10
```

## Bonnes pratiques

- L'ordre qui marche : **DISM** (répare la source) puis **sfc**.
- Avant de réparer, note le message d'erreur exact et l'ID d'événement : c'est ce qu'on cherche ensuite.
- ID utiles : **41** (redémarrage inattendu), **6008** (arrêt brutal), **7034/7031** (service planté), **1000** (application plantée).
- Crée un point de restauration avant une intervention risquée sur un poste.
- Un problème « depuis hier » ? Regarde les dernières mises à jour et installations en premier.
