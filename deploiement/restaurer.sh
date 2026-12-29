#!/usr/bin/env bash
# =====================================================================
#  Restauration de Codexyon depuis une archive de sauvegarde
#    sudo codexyon-restaurer                      liste les sauvegardes disponibles
#    sudo codexyon-restaurer codexyon-2026-…tar.gz restaure cette archive
#  Les données actuelles sont gardées à côté (…avant-restauration-DATE) : rien n'est perdu.
# =====================================================================
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo "Lance cette commande avec sudo." >&2; exit 1; }
if   [[ -f /etc/codexyon/sauvegarde.conf ]];        then CONF=/etc/codexyon/sauvegarde.conf
elif [[ -f /opt/codexyon-docker/sauvegarde.conf ]]; then CONF=/opt/codexyon-docker/sauvegarde.conf
else echo "Aucune sauvegarde configurée (relance install.sh pour l'activer)." >&2; exit 1; fi
# shellcheck source=/dev/null
. "$CONF"

if [[ $# -eq 0 ]]; then
  echo "Sauvegardes disponibles dans $DOSSIER :"
  find "$DOSSIER" -maxdepth 1 -name 'codexyon-*.tar.gz' -printf '  %f  (%s octets)\n' | sort -r
  echo; echo "Pour restaurer : sudo codexyon-restaurer <nom du fichier>"; exit 0
fi
ARCHIVE="$1"; [[ -f "$ARCHIVE" ]] || ARCHIVE="$DOSSIER/$1"
[[ -f "$ARCHIVE" ]] || { echo "Archive introuvable : $1" >&2; exit 1; }
tar -tzf "$ARCHIVE" >/dev/null || { echo "Archive illisible : $ARCHIVE" >&2; exit 1; }

read -rp "Restaurer $(basename "$ARCHIVE") ? Les données actuelles seront mises de côté. (o/n) [n] : " R
[[ "$R" =~ ^[oOyY] ]] || { echo "Annulé."; exit 0; }

arreter()   { if [[ "$MODE" == docker ]]; then (cd "$DOCK" && docker compose stop -t 20 >/dev/null 2>&1); else systemctl stop codexyon; fi; }
demarrer()  { if [[ "$MODE" == docker ]]; then (cd "$DOCK" && docker compose start >/dev/null 2>&1); else systemctl start codexyon; fi; }
arreter
COTE="$DONNEES.avant-restauration-$(date +%Y%m%d-%H%M%S)"
mv "$DONNEES" "$COTE"
mkdir -p "$DONNEES"
tar -xzf "$ARCHIVE" -C "$DONNEES" --strip-components=1
if [[ "$MODE" == docker ]]; then chown -R 10001:10001 "$DONNEES"; else chown -R codexyon:codexyon "$DONNEES"; fi
chmod 700 "$DONNEES"
demarrer
echo "Restauré depuis $(basename "$ARCHIVE")."
echo "Les données d'avant sont gardées dans $COTE (à supprimer quand tout est vérifié)."
