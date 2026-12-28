=== net-osi | Modèles OSI et TCP/IP | Les couches, ce qu'on y trouve et comment s'en servir pour dépanner | osi, tcp/ip, couches

| Couche OSI | Nom | Exemples | Équipement | Unité |
|---|---|---|---|---|
| 7 | Application | HTTP, DNS, SMTP, SSH | Proxy, pare-feu applicatif | Données |
| 6 | Présentation | TLS, encodage | | Données |
| 5 | Session | RPC, SMB (sessions) | | Données |
| 4 | Transport | TCP, UDP | Pare-feu | Segment / datagramme |
| 3 | Réseau | IP, ICMP, OSPF | Routeur, switch L3 | Paquet |
| 2 | Liaison | Ethernet, VLAN 802.1Q, ARP, Wi-Fi | Switch, point d'accès | Trame |
| 1 | Physique | Câble, fibre, radio | Câble, hub, répéteur | Bit |

TCP/IP regroupe en 4 couches : Accès réseau (1-2), Internet (3), Transport (4), Application (5-7).

**TCP** : connexion (poignée de main SYN, SYN-ACK, ACK), fiable, ordonné. **UDP** : sans connexion, rapide, sans garantie (DNS, DHCP, VoIP, streaming).

## Commandes

Dépanner couche par couche, de bas en haut :

```bash
ip -br link                     # 1-2 : l'interface est-elle UP, le câble branché ?
ip neigh                        # 2   : la passerelle répond-elle en ARP ?
ping -c 3 192.168.1.1           # 3   : la passerelle répond-elle ?
ping -c 3 9.9.9.9               # 3   : sortie Internet ?
dig +short example.com          # 7   : la résolution DNS marche-t-elle ?
nc -zv example.com 443          # 4   : le port est-il joignable ?
curl -I https://example.com     # 7   : le service répond-il ?
```

## Bonnes pratiques

- Dépanne **de bas en haut** : inutile de chercher un problème DNS si le câble est débranché.
- « Ça ping mais le site ne marche pas » : couche 3 OK, cherche en 4 (port, pare-feu) ou 7 (service, DNS).
- Note à quelle couche le problème s'est arrêté : c'est le cœur de ton rapport d'incident.

=== net-ipv4 | Adressage IPv4 et sous-réseaux | CIDR, masques, plages privées, calcul rapide | ipv4, cidr, masque, subnetting

## Plages à connaître

| Plage | Usage |
|---|---|
| 10.0.0.0/8 | Privée (grandes entreprises) |
| 172.16.0.0/12 | Privée (172.16 à 172.31) |
| 192.168.0.0/16 | Privée (maison, PME) |
| 127.0.0.0/8 | Boucle locale |
| 169.254.0.0/16 | APIPA : pas de DHCP reçu |
| 100.64.0.0/10 | CGNAT (opérateurs) |

## Table des masques

| CIDR | Masque | Adresses | Hôtes utilisables |
|---|---|---|---|
| /30 | 255.255.255.252 | 4 | 2 (liaison point à point) |
| /29 | 255.255.255.248 | 8 | 6 |
| /28 | 255.255.255.240 | 16 | 14 |
| /27 | 255.255.255.224 | 32 | 30 |
| /26 | 255.255.255.192 | 64 | 62 |
| /25 | 255.255.255.128 | 128 | 126 |
| /24 | 255.255.255.0 | 256 | 254 |
| /23 | 255.255.254.0 | 512 | 510 |
| /22 | 255.255.252.0 | 1024 | 1022 |
| /16 | 255.255.0.0 | 65 536 | 65 534 |

Hôtes utilisables = 2^(32 − CIDR) − 2 (adresse réseau et broadcast).

**Exemple** : 192.168.10.77/26 → blocs de 64 → réseau **192.168.10.64**, broadcast **192.168.10.127**, hôtes .65 à .126.

## Commandes

```bash
ipcalc 192.168.10.77/26         # calcul complet (paquet ipcalc)
sipcalc 10.0.0.0/22
```

## Bonnes pratiques

- Un plan d'adressage écrit : un sous-réseau par usage (serveurs, postes, Wi-Fi invités, IoT, administration).
- Évite 192.168.0.0/24 et 192.168.1.0/24 en entreprise : conflits assurés avec les box des télétravailleurs en VPN.
- Garde de la marge : prévois des /23 ou /22 là où la croissance est probable.
- Réserve les premières adresses (.1 passerelle, .2 à .20 équipements réseau et serveurs) et documente-les.

=== net-ports | Ports courants | Les ports à connaître par cœur | ports, tcp, udp

| Port | Proto | Service |
|---|---|---|
| 20/21 | TCP | FTP (à éviter, en clair) |
| 22 | TCP | SSH, SFTP |
| 23 | TCP | Telnet (à proscrire) |
| 25 / 465 / 587 | TCP | SMTP / SMTPS / soumission |
| 53 | UDP/TCP | DNS |
| 67/68 | UDP | DHCP |
| 69 | UDP | TFTP |
| 80 / 443 | TCP | HTTP / HTTPS (443 aussi en UDP pour HTTP/3) |
| 88 | TCP/UDP | Kerberos |
| 110 / 995 | TCP | POP3 / POP3S |
| 123 | UDP | NTP |
| 135 | TCP | RPC Windows |
| 137-139 | UDP/TCP | NetBIOS |
| 143 / 993 | TCP | IMAP / IMAPS |
| 161/162 | UDP | SNMP / traps |
| 389 / 636 | TCP | LDAP / LDAPS |
| 445 | TCP | SMB |
| 514 | UDP | Syslog |
| 1433 | TCP | SQL Server |
| 1812/1813 | UDP | RADIUS |
| 3306 | TCP | MySQL / MariaDB |
| 3389 | TCP | RDP |
| 5432 | TCP | PostgreSQL |
| 5985/5986 | TCP | WinRM HTTP / HTTPS |
| 8080 / 8443 | TCP | HTTP / HTTPS alternatifs |
| 51820 | UDP | WireGuard |
| 1194 | UDP | OpenVPN |

## Commandes

```bash
ss -tulpn                       # ports ouverts sur la machine (Linux)
nc -zv srv 3389                 # tester un port distant
grep -w 445 /etc/services       # retrouver un service par son port
```

```powershell
Test-NetConnection srv -Port 3389
Get-NetTCPConnection -State Listen
```

## Bonnes pratiques

- N'expose **jamais** RDP (3389), SMB (445), SSH sans clé ou les bases de données directement sur Internet : passe par un VPN.
- Changer un port par défaut n'est pas une sécurité, seulement une réduction du bruit dans les journaux.
- Ferme tout par défaut au pare-feu, puis ouvre port par port avec une justification écrite.

=== net-cisco | Cisco IOS : configuration de base | Modes, sécurité de base, interfaces, sauvegarde | cisco, ios, switch, routeur

## Commandes

```
enable                                  ! mode privilégié
configure terminal                      ! mode configuration
hostname SW-ETAGE1
no ip domain-lookup                     ! évite d'attendre après une faute de frappe
enable secret <MotDePasseFort>
service password-encryption
banner motd ^Acces reserve au personnel autorise^
```

Accès SSH au lieu de Telnet :

```
ip domain-name corp.local
crypto key generate rsa modulus 2048
username admin privilege 15 secret <MotDePasse>
ip ssh version 2
line vty 0 15
 transport input ssh
 login local
 exec-timeout 10 0
line console 0
 login local
 logging synchronous
```

Interfaces et IP d'administration :

```
interface vlan 99
 ip address 192.168.99.2 255.255.255.0
 no shutdown
ip default-gateway 192.168.99.1
interface range fa0/10 - 24
 shutdown                               ! ports inutilisés éteints
```

Vérifier et sauvegarder :

```
show running-config
show ip interface brief
show interfaces status
show mac address-table
show cdp neighbors
show version
copy running-config startup-config      ! ou : write memory
copy running-config tftp:
```

## Bonnes pratiques

- `copy run start` après chaque changement validé, sinon tout est perdu au redémarrage.
- SSH uniquement, avec des comptes locaux ou RADIUS/TACACS+ ; jamais Telnet.
- Éteins les ports non utilisés et mets-les dans un VLAN « parking ».
- Sauvegarde automatique des configurations (Oxidized, RANCID, ou script) et versionnée.
- Synchronise l'heure (NTP) et envoie les journaux vers un serveur syslog : indispensable pour enquêter.

=== net-vlan | VLAN et trunks | Segmenter le réseau, 802.1Q, routage inter-VLAN | vlan, trunk, 802.1q

Un VLAN = un réseau logique séparé sur le même switch. Les trunks transportent plusieurs VLAN, marqués **802.1Q**.

## Commandes (Cisco)

```
vlan 10
 name SERVEURS
vlan 20
 name POSTES
vlan 99
 name ADMIN

interface fa0/5
 switchport mode access
 switchport access vlan 20
 spanning-tree portfast                 ! port poste : pas d'attente STP

interface gi0/1
 switchport mode trunk
 switchport trunk allowed vlan 10,20,99
 switchport trunk native vlan 999       ! VLAN natif inutilisé
 switchport nonegotiate                 ! pas de DTP

show vlan brief
show interfaces trunk
```

Routage inter-VLAN sur un switch de niveau 3 :

```
ip routing
interface vlan 10
 ip address 192.168.10.1 255.255.255.0
interface vlan 20
 ip address 192.168.20.1 255.255.255.0
 ip helper-address 192.168.10.6          ! relais DHCP vers le serveur
```

Sous Linux :

```bash
sudo ip link add link eno1 name eno1.20 type vlan id 20
sudo ip addr add 192.168.20.5/24 dev eno1.20 && sudo ip link set eno1.20 up
```

## Bonnes pratiques

- Sépare au minimum : serveurs, postes, Wi-Fi invités, téléphonie, caméras/IoT, administration.
- Filtre **entre** les VLAN (ACL ou pare-feu) : séparer sans filtrer ne protège pas.
- Ne laisse pas le VLAN 1 en usage ; change le VLAN natif des trunks pour un VLAN vide.
- Limite les VLAN autorisés sur chaque trunk au strict nécessaire.
- Active BPDU Guard sur les ports d'accès pour éviter les boucles.

=== net-routage | Routage statique et OSPF | Routes, route par défaut, OSPF de base | routage, ospf, route statique

## Commandes

```
! Cisco : route statique et route par défaut
ip route 10.20.0.0 255.255.0.0 192.168.1.254
ip route 0.0.0.0 0.0.0.0 203.0.113.1

! OSPF de base
router ospf 1
 router-id 1.1.1.1
 network 192.168.10.0 0.0.0.255 area 0
 network 10.0.0.0 0.0.0.3 area 0
 passive-interface default
 no passive-interface gi0/0

show ip route
show ip ospf neighbor
show ip protocols
```

```bash
# Linux
ip route add 10.20.0.0/16 via 192.168.1.254
ip route get 10.20.5.4                  # quelle route sera utilisée
sudo sysctl -w net.ipv4.ip_forward=1    # faire de la machine un routeur
traceroute 10.20.5.4
```

```powershell
# Windows
route print
New-NetRoute -DestinationPrefix 10.20.0.0/16 -NextHop 192.168.1.254 -InterfaceAlias Ethernet
```

## Bonnes pratiques

- Petit réseau stable : routes statiques. Plusieurs sites ou liens redondants : OSPF.
- `passive-interface default` puis n'active OSPF que sur les liens entre routeurs : pas d'annonces vers les postes.
- Fixe le `router-id` à la main : il reste stable même si une interface tombe.
- Documente le schéma de routage ; une route oubliée peut créer une boucle ou un trou noir.

=== net-dns | DNS : fonctionnement et diagnostic | Enregistrements, résolution, dig et nslookup | dns, dig, nslookup, enregistrements

| Type | Rôle |
|---|---|
| A / AAAA | Nom → IPv4 / IPv6 |
| CNAME | Alias vers un autre nom |
| MX | Serveurs mail du domaine |
| TXT | Texte (SPF, DKIM, DMARC, vérifications) |
| NS | Serveurs faisant autorité pour la zone |
| PTR | IP → nom (résolution inverse) |
| SRV | Service (ex. `_ldap._tcp` pour trouver un DC) |
| SOA | Infos de zone (serveur primaire, numéro de série) |

## Commandes

```bash
dig example.com                         # réponse complète
dig +short example.com A
dig MX example.com
dig @9.9.9.9 example.com                # interroger un serveur précis
dig +trace example.com                  # suivre la résolution depuis la racine
dig -x 192.0.2.10                       # résolution inverse
dig TXT _dmarc.example.com
dig _ldap._tcp.dc._msdcs.corp.local SRV # trouver les contrôleurs de domaine
```

```powershell
nslookup example.com 9.9.9.9
Resolve-DnsName example.com -Type MX
ipconfig /displaydns ; ipconfig /flushdns
```

## Bonnes pratiques

- Baisse le **TTL** (ex. 300 s) quelques jours avant une migration, remonte-le ensuite.
- Pour la messagerie : **SPF**, **DKIM** et **DMARC** sur chaque domaine, même ceux qui n'envoient pas de mail.
- Au moins deux serveurs DNS ; teste les deux.
- « Ça marche avec l'IP, pas avec le nom » : c'est du DNS. Compare la réponse de ton DNS et d'un DNS public.
- N'oublie pas les enregistrements PTR pour les serveurs mail.

=== net-dhcp | DHCP | Échange DORA, options, relais et dépannage | dhcp, dora, bail

Échange **DORA** : **D**iscover (client, broadcast) → **O**ffer (serveur) → **R**equest (client) → **A**ck (serveur).

Options courantes : 3 (passerelle), 6 (DNS), 15 (nom de domaine), 42 (NTP), 66/67 (démarrage PXE).

## Commandes

```bash
sudo dhclient -r && sudo dhclient -v eno1        # relâcher et redemander (Linux)
sudo tcpdump -ni eno1 port 67 or port 68         # voir l'échange DHCP
journalctl -u isc-dhcp-server -f                 # côté serveur ISC
```

```powershell
ipconfig /release ; ipconfig /renew
ipconfig /all | Select-String "DHCP|Bail|Lease"
```

## Bonnes pratiques

- Une adresse **169.254.x.x** = le client n'a reçu aucune réponse DHCP : vérifie câble, VLAN, relais, serveur.
- Les routeurs ou switchs L3 doivent relayer le DHCP vers le serveur (`ip helper-address`) pour chaque VLAN.
- Active **DHCP Snooping** sur les switchs pour bloquer les faux serveurs DHCP.
- Surveille le remplissage des étendues : une étendue pleine = nouveaux appareils sans réseau.

=== net-diag | Diagnostic réseau | ping, traceroute, mtr, capture de paquets | ping, traceroute, mtr, tcpdump, wireshark

## Commandes

```bash
ping -c 4 srv                           # joignabilité et latence
ping -M do -s 1472 srv                  # tester la MTU (1472 + 28 = 1500)
traceroute -n srv                       # chemin réseau
mtr -rwc 100 srv                        # traceroute + perte, rapport sur 100 envois
nc -zv srv 443                          # port joignable ?
curl -v https://srv                     # détail HTTP et TLS
iperf3 -s   /   iperf3 -c srv           # débit entre deux machines
```

Capture :

```bash
sudo tcpdump -ni eno1 host 192.168.1.50
sudo tcpdump -ni eno1 port 53
sudo tcpdump -ni any -w capture.pcap 'tcp port 443'      # à ouvrir dans Wireshark
```

Filtres Wireshark utiles :

```
ip.addr == 192.168.1.50
tcp.port == 443
dns
tcp.flags.reset == 1           # connexions coupées
tcp.analysis.retransmission    # retransmissions (perte, lien saturé)
```

```powershell
tracert -d srv
pathping srv
pktmon start --capture ; pktmon stop    # capture native Windows
```

## Bonnes pratiques

- Un ping qui échoue ne prouve rien à lui seul : beaucoup de pare-feux bloquent l'ICMP. Teste aussi le port.
- `mtr` plutôt que `traceroute` pour une perte intermittente : il montre où ça perd, dans la durée.
- Capture des deux côtés quand c'est possible : tu vois qui ne reçoit pas quoi.
- Ne capture que sur ton propre réseau ou avec autorisation écrite ; une capture peut contenir des données personnelles.

=== net-ipv6 | IPv6 : les bases | Notation, types d'adresses, SLAAC et commandes | ipv6, slaac

- Adresse sur 128 bits, notée en hexadécimal : `2001:db8:0:1::25`. `::` remplace une suite de zéros (une seule fois).
- Un réseau local fait **/64**. Pas de broadcast, mais du multicast.

| Préfixe | Type |
|---|---|
| 2000::/3 | Globale (routable sur Internet) |
| fe80::/10 | Lien local (toujours présente) |
| fc00::/7 (fd00::/8) | Unique locale (équivalent des IP privées) |
| ::1 | Boucle locale |
| ff00::/8 | Multicast |

Attribution : **SLAAC** (le routeur annonce le préfixe, l'hôte fabrique son adresse), DHCPv6, ou statique.

## Commandes

```bash
ip -6 a ; ip -6 r
ping -6 2001:4860:4860::8888
ip -6 neigh                             # équivalent de la table ARP (NDP)
```

```powershell
Get-NetIPAddress -AddressFamily IPv6
ping -6 2606:4700:4700::1111
```

## Bonnes pratiques

- Si l'IPv6 est actif, ton pare-feu doit filtrer l'IPv6 **aussi** : c'est un oubli fréquent.
- Ne désactive pas IPv6 sous Windows à l'aveugle : certains composants en dépendent. Filtre plutôt.
- Active RA Guard sur les switchs pour bloquer les fausses annonces de routeur.
