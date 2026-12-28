=== web-apache | Apache | Sites, modules, tests et journaux | apache, httpd, vhost

## Commandes

```bash
sudo apache2ctl configtest                      # toujours avant un reload
sudo systemctl reload apache2
sudo a2ensite monsite ; sudo a2dissite 000-default
sudo a2enmod ssl headers rewrite proxy proxy_http
apache2ctl -S                                   # quels sites écoutent sur quel port
apache2ctl -M                                   # modules chargés
sudo tail -f /var/log/apache2/error.log
```

Site, `/etc/apache2/sites-available/monsite.conf` :

```apache
<VirtualHost *:80>
    ServerName intranet.corp.local
    DocumentRoot /var/www/intranet

    <Directory /var/www/intranet>
        Options -Indexes
        AllowOverride None
        Require all granted
    </Directory>

    ErrorLog ${APACHE_LOG_DIR}/intranet-error.log
    CustomLog ${APACHE_LOG_DIR}/intranet-access.log combined
</VirtualHost>
```

En-têtes de sécurité (`/etc/apache2/conf-available/securite.conf`) :

```apache
ServerTokens Prod
ServerSignature Off
Header always set X-Content-Type-Options "nosniff"
Header always set Referrer-Policy "strict-origin-when-cross-origin"
Header always set X-Frame-Options "SAMEORIGIN"
```

## Bonnes pratiques

- `configtest` avant chaque `reload` : une faute de frappe peut arrêter tous les sites.
- `Options -Indexes` partout : pas de liste de fichiers affichée par erreur.
- Masque la version (`ServerTokens Prod`, `ServerSignature Off`).
- Un fichier par site dans `sites-available`, activé avec `a2ensite`.
- Sauvegarde les configs ailleurs que dans `sites-enabled` (Apache charge tout ce qui s'y trouve).

=== web-nginx | Nginx et reverse proxy | Publier une appli derrière Nginx avec HTTPS | nginx, reverse proxy, proxy_pass

## Commandes

```bash
sudo nginx -t && sudo systemctl reload nginx
sudo ln -s /etc/nginx/sites-available/appli /etc/nginx/sites-enabled/
sudo tail -f /var/log/nginx/error.log
```

`/etc/nginx/sites-available/appli` :

```nginx
server {
    listen 80;
    server_name appli.exemple.fr;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;          # Nginx 1.25.1 et plus : « listen 443 ssl; » + « http2 on; »
    server_name appli.exemple.fr;

    ssl_certificate     /etc/letsencrypt/live/appli.exemple.fr/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/appli.exemple.fr/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;

    add_header Strict-Transport-Security "max-age=31536000" always;
    client_max_body_size 50m;

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        # WebSocket
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

## Bonnes pratiques

- L'appli écoute sur `127.0.0.1` et seul le proxy est exposé.
- Redirection systématique HTTP → HTTPS, puis HSTS une fois que tout marche en HTTPS.
- Ne publie **jamais** une interface d'administration (routeur, NAS, hyperviseur, gestion des comptes) sur Internet : VPN.
- Ajoute une authentification ou une liste d'IP autorisées (`allow` / `deny`) devant les outils internes.
- Les autres proxys (Zoraxy, Nginx Proxy Manager, Traefik, Caddy) suivent les mêmes principes.

=== web-certbot | Certificats Let's Encrypt | Obtenir et renouveler des certificats gratuits | letsencrypt, certbot, acme, https

## Commandes

```bash
sudo apt install certbot python3-certbot-nginx      # ou python3-certbot-apache
sudo certbot --nginx -d appli.exemple.fr            # obtenir + configurer Nginx
sudo certbot certonly --standalone -d appli.exemple.fr   # sans serveur web (port 80 libre)
sudo certbot certificates                           # certificats et dates
sudo certbot renew --dry-run                        # tester le renouvellement
systemctl list-timers | grep certbot                # renouvellement automatique
```

Défi DNS (wildcard ou serveur non exposé) :

```bash
sudo certbot certonly --manual --preferred-challenges dns -d "*.exemple.fr"
```

## Bonnes pratiques

- Vérifie que `certbot renew --dry-run` passe : sinon le site tombe au bout de 90 jours.
- Le port 80 doit rester joignable depuis Internet pour le défi HTTP, ou utilise le défi DNS.
- Pour un wildcard ou un serveur interne, utilise le défi DNS avec un plugin de ton hébergeur DNS (automatique).
- Surveille l'expiration avec ta supervision, en plus du renouvellement automatique.
