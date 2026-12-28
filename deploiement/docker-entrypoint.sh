#!/bin/sh
# Premier démarrage : crée la clé de données et le compte administrateur principal, puis lance le serveur.
set -e
[ -f "$CODEX_CONFIG" ] || { echo "Configuration absente : copie config.example.json vers ./config/config.json" >&2; exit 1; }
python /opt/codexyon/app/main.py --initialiser
unset CODEX_ADMIN_MDP
exec python /opt/codexyon/app/main.py
