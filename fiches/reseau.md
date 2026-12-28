=== reseau-diagnostic | Diagnostiquer une connexion | Trouver où ça coince, de la carte réseau jusqu'au service | ping, dns, traceroute, ports, diagnostic

On teste dans l'ordre, du plus proche au plus loin.

## Commandes

```bash
ip -br a                     # 1. la carte a-t-elle une adresse ?
ip route                     # 2. quelle est la passerelle ?
ping -c 3 192.168.1.1        # 3. la passerelle répond-elle ?
ping -c 3 1.1.1.1            # 4. Internet répond-il ?
nslookup exemple.fr          # 5. le DNS fonctionne-t-il ?
traceroute exemple.fr        # 6. où le chemin s'arrête-t-il ?
nc -zv serveur 443           # 7. le port du service est-il ouvert ?
ss -tlnp                     # côté serveur : qui écoute sur quels ports ?
```

## Bonnes pratiques

- Si l'adresse IP répond mais pas le nom, c'est le DNS.
- Un `ping` bloqué ne prouve pas que la machine est éteinte : beaucoup de pare-feu le refusent.
