#!/usr/bin/env bash
# =====================================================================
#  Sauvegarde de Codexyon (lancée chaque nuit par le minuteur systemd codexyon-sauvegarde.timer)
#    codexyon-sauvegarde [fichier de réglages]      (par défaut /etc/codexyon/sauvegarde.conf)
#  Archive le dossier des données (mémos chiffrés, images, comptes, journal) et garde JOURS jours.
#  La clé de chiffrement n'est PAS dans l'archive : elle se sauvegarde à part, une fois.
# =====================================================================
set -euo pipefail
CONF="${1:-/etc/codexyon/sauvegarde.conf}"
[[ -f "$CONF" ]] || { echo "Réglages introuvables : $CONF" >&2; exit 1; }
# shellcheck source=/dev/null
. "$CONF"
: "${DONNEES:?}" "${DOSSIER:?}" "${JOURS:=14}"
[[ -d "$DONNEES" ]] || { echo "Dossier des données introuvable : $DONNEES" >&2; exit 1; }

journal() {   # une ligne dans le journal d'activité de l'appli (visible dans « Journal d'activité »)
  [[ -f "$DONNEES/audit.log" ]] || return 0
  printf '{"t": %s, "action": "%s", "utilisateur": "systeme", "ip": "", %s}\n' "$(date +%s)" "$1" "$2" >> "$DONNEES/audit.log"
}

install -d -m 700 "$DOSSIER"
NOM="codexyon-$(date +%Y-%m-%d_%H%M%S).tar.gz"
if ! tar -czf "$DOSSIER/.$NOM.partiel" -C "$(dirname "$DONNEES")" --exclude='*.tmp' "$(basename "$DONNEES")" 2>/tmp/codexyon-sauvegarde.err; then
  journal sauvegarde_echec "\"erreur\": \"$(head -c 200 /tmp/codexyon-sauvegarde.err | tr -d '"\\\n')\""
  rm -f "$DOSSIER/.$NOM.partiel"; cat /tmp/codexyon-sauvegarde.err >&2; exit 1
fi
chmod 600 "$DOSSIER/.$NOM.partiel"; mv "$DOSSIER/.$NOM.partiel" "$DOSSIER/$NOM"

# rotation : on garde les JOURS derniers jours (et toujours au moins la dernière archive)
find "$DOSSIER" -maxdepth 1 -name 'codexyon-*.tar.gz' ! -name "$NOM" -mtime "+$((JOURS - 1))" -delete

TAILLE="$(du -h "$DOSSIER/$NOM" | cut -f1)"
journal sauvegarde "\"fichier\": \"$NOM\", \"taille\": \"$TAILLE\""
echo "Sauvegarde faite : $DOSSIER/$NOM ($TAILLE)"
