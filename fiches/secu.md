=== sec-linux | Durcissement Linux | SSH, comptes, services, mises à jour et audit | durcissement, hardening, ssh, lynis

## Commandes

SSH, dans `/etc/ssh/sshd_config.d/durcissement.conf` :

```
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
PubkeyAuthentication yes
MaxAuthTries 3
LoginGraceTime 30
AllowGroups ssh-admins
X11Forwarding no
```

```bash
sudo sshd -t && sudo systemctl reload ssh       # tester puis appliquer (garde ta session ouverte !)
```

```bash
ss -tulpn                                       # services exposés
systemctl list-unit-files --state=enabled       # services activés
sudo apt purge telnetd rsh-server               # retirer ce qui n'a rien à faire là
sudo awk -F: '$3==0' /etc/passwd                # comptes avec UID 0 (seulement root)
sudo find / -xdev -perm -4000 -type f 2>/dev/null   # programmes SUID
sudo apt install lynis && sudo lynis audit system   # audit complet avec score
```

Réglages noyau, `/etc/sysctl.d/90-durcissement.conf` :

```
net.ipv4.conf.all.rp_filter = 1
net.ipv4.conf.all.accept_redirects = 0
net.ipv4.conf.all.send_redirects = 0
net.ipv4.icmp_echo_ignore_broadcasts = 1
net.ipv4.tcp_syncookies = 1
kernel.kptr_restrict = 2
kernel.dmesg_restrict = 1
```

```bash
sudo sysctl --system
```

## Bonnes pratiques

- Garde une session SSH ouverte pendant que tu testes une nouvelle config SSH dans une deuxième fenêtre.
- **Moindre privilège** : chaque service avec son compte, chaque admin avec son compte et sudo.
- Moins de logiciels = moins de failles : désinstalle ce qui ne sert pas.
- Mises à jour de sécurité automatiques (`unattended-upgrades`), journaux envoyés hors de la machine.
- Pare-feu actif (ufw / nftables) et fail2ban sur les services exposés.
- Référentiels : guide de configuration Linux de l'**ANSSI**, benchmarks **CIS** ; mesure avec Lynis.

=== sec-windows | Durcissement Windows | Comptes, protocoles anciens, Defender, journalisation | durcissement, windows, defender, laps

## Commandes

```powershell
# Protocoles anciens
Set-SmbServerConfiguration -EnableSMB1Protocol $false -Force
Disable-WindowsOptionalFeature -Online -FeatureName SMB1Protocol -NoRestart
Get-SmbServerConfiguration | Select-Object EnableSMB1Protocol, RequireSecuritySignature

# Defender
Get-MpComputerStatus | Select-Object AMServiceEnabled, RealTimeProtectionEnabled, AntivirusSignatureLastUpdated
Update-MpSignature ; Start-MpScan -ScanType QuickScan
Set-MpPreference -PUAProtection Enabled

# Pare-feu
Get-NetFirewallProfile | Select-Object Name, Enabled, DefaultInboundAction
Set-NetFirewallProfile -All -Enabled True -DefaultInboundAction Block

# BitLocker
manage-bde -status
Get-BitLockerVolume

# Administrateurs locaux
Get-LocalGroupMember -SID S-1-5-32-544          # groupe Administrateurs, quelle que soit la langue
```

## Bonnes pratiques

- Désactive **SMBv1**, **LLMNR** et **NetBIOS** ; exige la signature SMB.
- **LAPS** pour des mots de passe d'administrateur local uniques par machine.
- Les utilisateurs ne sont **pas** administrateurs de leur poste.
- BitLocker sur tous les portables, clés de récupération sauvegardées dans l'AD ou Entra ID.
- Active la journalisation avancée : création de processus (4688 avec ligne de commande), PowerShell Script Block Logging, et pense à Sysmon.
- Applique les **Security Baselines** Microsoft par GPO, puis ajuste.
- Admins : poste d'administration dédié ou au moins compte séparé ; pas de navigation web avec un compte admin.

=== sec-pare-feu | Pare-feu Linux | ufw, nftables et iptables | pare-feu, firewall, ufw, nftables, iptables

## Commandes

ufw (le plus simple) :

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow from 192.168.1.0/24 to any port 22 proto tcp     # SSH depuis le LAN seulement
sudo ufw allow 443/tcp
sudo ufw limit 22/tcp                                           # limite les tentatives répétées
sudo ufw enable
sudo ufw status numbered
sudo ufw delete 3
```

nftables, `/etc/nftables.conf` :

```
table inet filtre {
  chain entree {
    type filter hook input priority 0; policy drop;
    ct state established,related accept
    iif lo accept
    ip protocol icmp accept
    ip6 nexthdr icmpv6 accept
    ip saddr 192.168.1.0/24 tcp dport 22 accept
    tcp dport { 80, 443 } accept
  }
}
```

```bash
sudo nft -c -f /etc/nftables.conf       # vérifier la syntaxe
sudo systemctl enable --now nftables
sudo nft list ruleset
```

iptables (ancien, encore très présent) :

```bash
sudo iptables -L -n -v --line-numbers
sudo iptables -A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
sudo iptables -A INPUT -p tcp --dport 22 -s 192.168.1.0/24 -j ACCEPT
sudo iptables -P INPUT DROP
sudo apt install iptables-persistent && sudo netfilter-persistent save
```

## Bonnes pratiques

- **Tout bloquer en entrée**, puis ouvrir au cas par cas avec une source précise quand c'est possible.
- À distance : autorise SSH **avant** d'activer la politique `drop`, sinon tu te coupes toi-même.
- Docker contourne ufw pour les ports publiés : limite les ports au niveau de Docker (`127.0.0.1:port`) ou utilise la chaîne `DOCKER-USER`.
- Filtre aussi l'IPv6.
- Documente chaque règle (qui l'a demandée, pourquoi, jusqu'à quand).

=== sec-fail2ban | Fail2ban | Bannir automatiquement les attaques par force brute | fail2ban, bruteforce, ssh

## Commandes

```bash
sudo apt install fail2ban
```

`/etc/fail2ban/jail.local` :

```ini
[DEFAULT]
bantime  = 1h
findtime = 10m
maxretry = 5
ignoreip = 127.0.0.1/8 192.168.1.0/24
bantime.increment = true

[sshd]
enabled = true
backend = systemd
```

```bash
sudo systemctl enable --now fail2ban
sudo fail2ban-client status
sudo fail2ban-client status sshd                # IP bannies
sudo fail2ban-client set sshd unbanip 203.0.113.7
sudo fail2ban-regex /var/log/apache2/error.log /etc/fail2ban/filter.d/apache-auth.conf   # tester un filtre
```

## Bonnes pratiques

- Modifie `jail.local`, jamais `jail.conf` (écrasé par les mises à jour).
- Mets ton réseau d'administration dans `ignoreip` pour ne pas te bannir toi-même.
- `bantime.increment` : les récidivistes sont bannis de plus en plus longtemps.
- Fail2ban complète les clés SSH, il ne les remplace pas.

=== sec-tls | Certificats, TLS et OpenSSL | Lire, générer et vérifier des certificats | openssl, tls, certificats, pki, ssl

## Commandes

```bash
# Voir le certificat d'un site
openssl s_client -connect example.com:443 -servername example.com </dev/null 2>/dev/null \
  | openssl x509 -noout -subject -issuer -dates -ext subjectAltName

# Lire un fichier certificat
openssl x509 -in cert.pem -noout -text

# Clé + demande de certificat (CSR)
openssl req -new -newkey rsa:3072 -nodes -keyout srv.key -out srv.csr \
  -subj "/CN=srv.corp.local" -addext "subjectAltName=DNS:srv.corp.local,DNS:srv"

# Certificat autosigné (labo uniquement)
openssl req -x509 -newkey rsa:3072 -nodes -days 365 -keyout labo.key -out labo.crt -subj "/CN=labo.local"

# La clé correspond-elle au certificat ? (les deux empreintes doivent être identiques)
openssl x509 -noout -pubkey -in cert.pem | openssl sha256
openssl pkey -pubout -in srv.key | openssl sha256

# Conversions
openssl pkcs12 -export -inkey srv.key -in srv.crt -certfile chaine.crt -out srv.pfx   # pour Windows/IIS
openssl pkcs12 -in srv.pfx -nodes -out tout.pem
```

## Bonnes pratiques

- Seuls **TLS 1.2 et 1.3** doivent être acceptés ; désactive SSLv3, TLS 1.0 et 1.1.
- Le nom du serveur doit être dans le **SAN** (le champ CN seul n'est plus lu par les navigateurs).
- Clés privées en `chmod 600`, jamais envoyées par mail, jamais dans Git.
- Surveille les dates d'expiration et automatise le renouvellement (Let's Encrypt, ou ta PKI interne).
- Teste tes serveurs publics avec un outil d'analyse TLS (ex. SSL Labs, testssl.sh).
- En interne : une **PKI** (ex. AD CS) avec une autorité racine hors ligne plutôt que des autosignés partout.

=== sec-nmap | Audit réseau avec Nmap | Inventorier et vérifier ce qui est exposé sur ton réseau | nmap, scan, audit, inventaire

À utiliser **uniquement sur tes réseaux** ou avec une autorisation écrite.

## Commandes

```bash
nmap -sn 192.168.1.0/24                         # qui est allumé (découverte)
nmap 192.168.1.10                               # 1000 ports TCP les plus courants
nmap -p- 192.168.1.10                           # tous les ports TCP
nmap -sV -p 22,80,443 192.168.1.10              # versions des services
sudo nmap -sU --top-ports 50 192.168.1.10       # principaux ports UDP
sudo nmap -O 192.168.1.10                       # deviner le système
nmap --script ssl-enum-ciphers -p 443 srv       # protocoles TLS acceptés
nmap -oA audit-2026-12 192.168.1.0/24           # enregistrer les résultats (3 formats)
```

## Bonnes pratiques

- **Autorisation écrite** avant tout scan d'un réseau qui n'est pas le tien (voir la fiche Cadre légal).
- Compare les scans dans le temps : un nouveau port ouvert doit déclencher une question.
- Scanne aussi depuis l'extérieur (ce que voit Internet) et depuis chaque VLAN.
- Préviens les équipes avant un scan en journée : il peut déclencher des alertes ou gêner de vieux équipements.

=== sec-incident | Réponse à incident | Les étapes, les premiers réflexes et la collecte de preuves | incident, forensic, ransomware, réponse

Étapes (NIST) : **Préparation → Détection et analyse → Confinement → Éradication → Rétablissement → Retour d'expérience**.

## Premiers réflexes

1. **Ne pas éteindre** la machine (la mémoire contient des preuves) : l'**isoler du réseau** (débrancher le câble, couper le Wi-Fi, isoler via l'EDR).
2. Noter tout, avec l'heure : ce qui a été vu, par qui, ce qui a été fait.
3. Prévenir le responsable et, selon le cas, le RSSI, le DPO (données personnelles : la CNIL doit être notifiée sous 72 h si l'incident présente un risque), l'assurance.
4. Ne pas payer de rançon sans avis de spécialistes ; signaler sur **cybermalveillance.gouv.fr** et déposer plainte.
5. Changer les mots de passe **depuis une machine saine**.

## Commandes de collecte (Linux)

```bash
date -u ; uptime ; who -a ; last -Faiwx | head -50
ps auxwwf > /tmp/ir-processus.txt
ss -tupan > /tmp/ir-connexions.txt
ls -la /tmp /var/tmp /dev/shm
crontab -l ; ls -la /etc/cron.* ; systemctl list-timers --all
find / -xdev -mtime -2 -type f 2>/dev/null | head -200      # fichiers récemment modifiés
journalctl --since "2 days ago" > /tmp/ir-journal.txt
sha256sum fichier-suspect
```

## Commandes de collecte (Windows)

```powershell
Get-Process | Select-Object Name, Id, Path, StartTime | Export-Csv ir-processus.csv -NoTypeInformation
Get-NetTCPConnection | Where-Object State -eq Established | Export-Csv ir-connexions.csv -NoTypeInformation
Get-ScheduledTask | Where-Object State -ne Disabled | Select-Object TaskName, TaskPath, State
Get-CimInstance Win32_StartupCommand | Select-Object Name, Command, Location
Get-LocalUser ; Get-LocalGroupMember -SID S-1-5-32-544
Get-FileHash .\suspect.exe -Algorithm SHA256
```

## Bonnes pratiques

- Prépare **avant** : contacts d'urgence, procédure écrite et imprimée, sauvegardes hors ligne testées.
- Écris les sorties des commandes sur une clé USB dédiée, pas sur le disque de la machine analysée.
- Calcule l'empreinte (SHA-256) de chaque preuve collectée.
- Cherche la **porte d'entrée** avant de tout remettre en route, sinon l'attaquant revient.
- Termine par un retour d'expérience écrit : ce qui a marché, ce qui manquait, les actions décidées.

=== sec-evenements-windows | Événements de sécurité Windows | Les ID à surveiller et comment les chercher | event id, journaux, 4624, 4625, siem

| ID | Signification |
|---|---|
| 4624 | Ouverture de session réussie (type 2 local, 3 réseau, 10 RDP) |
| 4625 | Échec d'ouverture de session |
| 4634 / 4647 | Fermeture de session |
| 4648 | Connexion avec des identifiants explicites (runas) |
| 4672 | Session avec privilèges spéciaux (admin) |
| 4688 | Création de processus |
| 4697 / 7045 | Nouveau service installé |
| 4698 | Tâche planifiée créée |
| 4720 / 4726 | Compte créé / supprimé |
| 4728 / 4732 / 4756 | Ajout dans un groupe global / local / universel |
| 4740 | Compte verrouillé |
| 4767 | Compte déverrouillé |
| 4768 / 4769 / 4771 | Kerberos : ticket TGT / ticket de service / échec de pré-authentification |
| 1102 | Journal de sécurité effacé (très suspect) |
| 4104 | Bloc de script PowerShell (journal PowerShell/Operational) |

## Commandes

```powershell
# Échecs de connexion des dernières 24 h
Get-WinEvent -FilterHashtable @{LogName='Security'; Id=4625; StartTime=(Get-Date).AddDays(-1)} |
  Select-Object TimeCreated, @{n='Compte';e={$_.Properties[5].Value}}, @{n='IP';e={$_.Properties[19].Value}}

# Ajouts dans des groupes
Get-WinEvent -FilterHashtable @{LogName='Security'; Id=4728,4732,4756} -MaxEvents 20

# Qui a verrouillé un compte (sur le DC qui a le rôle PDC)
Get-WinEvent -FilterHashtable @{LogName='Security'; Id=4740} -MaxEvents 10 | Format-List TimeCreated, Message
```

## Bonnes pratiques

- Active la stratégie d'**audit avancée** par GPO, sinon une partie de ces événements n'existe pas.
- Agrandis le journal de sécurité (au moins 1 Go sur les DC) pour ne pas perdre l'historique.
- Centralise dans un SIEM (Wazuh, Graylog, Splunk…) : un attaquant efface les journaux locaux (1102).
- Alerte en priorité sur : ajouts dans les groupes d'admins, 1102, nouveaux services, rafales de 4625.

=== sec-wazuh | Wazuh (SIEM / XDR) | Agents, règles et commandes utiles | wazuh, siem, xdr, agents

## Commandes

```bash
# Gestionnaire
sudo systemctl status wazuh-manager
sudo /var/ossec/bin/agent_control -l             # agents et état
sudo /var/ossec/bin/manage_agents                # gestion manuelle
sudo tail -f /var/ossec/logs/alerts/alerts.json
sudo /var/ossec/bin/wazuh-logtest                # tester un décodeur ou une règle sur une ligne de journal
```

```bash
# Agent Linux
sudo systemctl restart wazuh-agent
sudo tail -f /var/ossec/logs/ossec.log
```

```powershell
# Agent Windows
Restart-Service WazuhSvc
Get-Content "C:\Program Files (x86)\ossec-agent\ossec.log" -Tail 50
```

Règle personnalisée, `/var/ossec/etc/rules/local_rules.xml` :

```xml
<group name="local,">
  <!-- Échec d'authentification SSH venant de l'extérieur du LAN : niveau relevé -->
  <rule id="100010" level="10">
    <if_sid>5716</if_sid>
    <srcip>!192.168.1.0/24</srcip>
    <description>Échec SSH depuis l'extérieur du réseau local</description>
  </rule>
</group>
```

## Bonnes pratiques

- Un agent sur **chaque** serveur et poste sensible ; une machine sans agent est un angle mort.
- Commence par le tableau de bord Sécurité et les modules SCA (conformité) et vulnérabilités avant d'écrire des règles.
- Règles personnalisées avec des ID à partir de **100000**, dans `local_rules.xml`.
- Envoie les alertes de niveau élevé vers un canal suivi (mail, Discord, Teams), pas seulement dans le tableau de bord.
- Accès à l'interface Wazuh depuis le réseau d'administration uniquement.

=== sec-vulns | Vulnérabilités : CVE, CVSS et correctifs | Comprendre, prioriser et suivre les failles | cve, cvss, vulnérabilités, patch

- **CVE** : identifiant unique d'une faille (CVE-2024-3094…).
- **CVSS** : note de gravité de 0 à 10 (critique ≥ 9, élevée 7-8,9, moyenne 4-6,9, faible < 4).
- **EPSS** : probabilité qu'elle soit exploitée bientôt. **KEV** (CISA) : liste des failles **déjà exploitées**.

## Où se tenir informé

- **CERT-FR** (alertes et avis de sécurité), bulletins des éditeurs (Patch Tuesday Microsoft, deuxième mardi du mois).
- Catalogue KEV de la CISA, NVD pour les détails d'une CVE.

## Commandes

```bash
apt list --upgradable 2>/dev/null | grep -i security
sudo apt install debsecan && debsecan --suite $(lsb_release -cs) --only-fixed    # paquets vulnérables corrigeables (Debian)
dpkg -l openssh-server ; ssh -V                                                  # versions installées
```

```powershell
Get-HotFix | Sort-Object InstalledOn -Descending | Select-Object -First 5
winget upgrade                                       # logiciels à mettre à jour
```

## Bonnes pratiques

- Priorise : **exposé sur Internet + exploité (KEV)** d'abord, puis CVSS élevé, puis le reste.
- Délais cibles écrits, par exemple : critique exposée sous 48 h, élevée sous 7 jours, le reste au cycle mensuel.
- Tiens un inventaire à jour (machines, versions) : on ne corrige pas ce qu'on ne connaît pas.
- Si le correctif n'existe pas : mesure de contournement (couper le service, filtrer au pare-feu) et suivi.
- Après correction, vérifie : scan ou contrôle de version.

=== sec-mdp | Mots de passe, MFA et comptes | Politique de mots de passe, MFA, gestion des secrets | mots de passe, mfa, 2fa, secrets

## Commandes

```bash
openssl rand -base64 24                         # mot de passe aléatoire
pwgen -s 20 1
sudo chage -l alice                             # expiration du mot de passe d'un compte
```

```powershell
Get-ADDefaultDomainPasswordPolicy
Get-ADFineGrainedPasswordPolicy -Filter *
net accounts                                    # politique locale
```

## Bonnes pratiques

- La **longueur** compte plus que la complexité : phrases de passe de 12 à 16 caractères minimum, plus pour les admins.
- **MFA** partout où c'est possible, en priorité : messagerie, VPN, accès distants, consoles d'administration, cloud.
- Un **gestionnaire de mots de passe** d'équipe (Bitwarden/Vaultwarden, KeePassXC…) plutôt qu'un fichier Excel.
- Pas de changement forcé tous les 90 jours sans raison : on change en cas de fuite soupçonnée.
- Bloque les mots de passe connus comme compromis (listes de fuites).
- Comptes de service : mots de passe longs et uniques, ou gMSA sous Windows.
- Recommandations détaillées : guide de l'**ANSSI** sur l'authentification multifacteur et les mots de passe.

=== sec-legal | Cadre légal et éthique | Ce qu'on a le droit de faire en sécurité informatique en France | légal, éthique, pentest, rgpd

Ceci est un résumé pratique, **pas un avis juridique**.

## Les règles de base

- Accéder ou se maintenir **sans droit** dans un système, même sans rien casser, est un délit (**articles 323-1 et suivants du Code pénal**). Les peines augmentent si des données sont modifiées ou si le système est perturbé.
- Détenir ou fournir des outils d'attaque **sans motif légitime** est aussi puni (article 323-3-1) : le cadre professionnel et l'autorisation comptent.
- Un test d'intrusion se fait avec une **autorisation écrite** du propriétaire : périmètre (IP, domaines), dates, techniques permises, contacts d'urgence.
- Le **RGPD** s'applique aux journaux, captures et sauvegardes qui contiennent des données personnelles.
- Lanceurs d'alerte et chercheurs : une faille trouvée se signale au propriétaire ou à l'**ANSSI**, sans l'exploiter plus que nécessaire.

## Bonnes pratiques

- Pas d'autorisation écrite = pas de test. Même « juste un petit scan ».
- Garde une trace de tout ce que tu fais pendant un test (commandes, heures).
- Pour t'entraîner : tes propres labos, ou des plateformes prévues pour (Root-Me, Hack The Box, TryHackMe, les CTF).
- Données trouvées pendant un test : ne les copie pas plus que nécessaire, supprime-les à la fin de la mission.
