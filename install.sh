#!/usr/bin/env bash
# =====================================================================
#  Installation de Codexyon sur un serveur Linux (Debian / Ubuntu)
#
#    sudo bash install.sh                     menu : service Linux ou Docker
#    sudo bash install.sh --mode systeme      service Linux (systemd), sans Docker
#    sudo bash install.sh --mode docker       conteneur Docker
#    sudo bash install.sh --port 8087         choisir le port sans question
#
#  Relancer le script = mise à jour : configuration, clé, comptes et mémos conservés.
# =====================================================================
set -euo pipefail
export PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:${PATH:-}"   # « su » sans « - » ne donne pas /usr/sbin (useradd, groupadd…)
grep -qi '^c\.utf-\?8$' <<<"$(locale -a 2>/dev/null)" && export LC_ALL=C.UTF-8   # pour aligner les accents

# ------------------------------------------------------------- affichage
if [[ -t 1 ]]; then
  V='\033[1;32m'; J='\033[1;33m'; R='\033[1;31m'; B='\033[1;36m'; G='\033[2m'; N='\033[0m'
else
  V=''; J=''; R=''; B=''; G=''; N=''
fi
ETAPE=0; TOTAL=0
etape() { ETAPE=$((ETAPE + 1)); echo -e "\n${B}[$ETAPE/$TOTAL]${N} ${V}$1${N}"; }
info()  { echo -e "      ${J}$1${N}"; }
ok()    { echo -e "      ${V}✔${N} $1"; }
stop()  { echo -e "\n${R}✘ ERREUR : $1${N}" >&2; exit 1; }
demander() { local q="$1" d="${2:-}" r; read -rp "      $q${d:+ [$d]} : " r; echo "${r:-$d}"; }
secret()   { local q="$1" r; read -rsp "      $q : " r; echo >&2; echo "$r"; }
banniere() {
  echo -e "${B}"
  echo "  ╭──────────────────────────────────────────────────────╮"
  echo "  │                                                      │"
  echo "  │      Codexyon · installation                         │"
  echo "  │      documentation technique d'équipe                │"
  echo "  │                                                      │"
  echo "  ╰──────────────────────────────────────────────────────╯"
  echo -e "${N}"
}
pad() { local t="$1" n="$2"; printf '%s%*s' "$t" $(( n > ${#t} ? n - ${#t} : 1 )) ''; }   # compte les caractères, pas les octets
# une ligne d'arborescence : préfixe, nom, explication (colonne alignée à LARG caractères)
LARG=28
branche() { echo -e "  ${G}$1${N}$(pad "$2" $((LARG - ${#1})))${G}${3:-}${N}"; }
ligne_boite() { echo -e "${V}  │${N}  $(pad "$1" 52)${V}│${N}"; }

# ------------------------------------------------------------- paquets, sans aucune question
# DEBIAN_FRONTEND : pas de fenêtre de configuration. NEEDRESTART_SUSPEND : Ubuntu ne demande pas
# quels services redémarrer et n'en redémarre aucun (Samba, SSH… continuent de tourner).
export DEBIAN_FRONTEND=noninteractive NEEDRESTART_SUSPEND=1 NEEDRESTART_MODE=l
APT_MAJ=0
paquets() {   # installe les paquets donnés, en silence ; la liste des paquets n'est rafraîchie qu'une fois
  [[ $APT_MAJ == 1 ]] || { apt-get update -qq >/dev/null 2>&1 || true; APT_MAJ=1; }
  apt-get install -y -qq -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold "$@" >/dev/null 2>&1
}
paquet_existe() { apt-cache show "$1" >/dev/null 2>&1; }

# ------------------------------------------------------------- port : libre, entre 1024 et 65535
port_occupe() {   # 0 = déjà utilisé par un autre programme
  python3 - "$1" <<'PY'
import socket, sys
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
try: s.bind(("0.0.0.0", int(sys.argv[1]))); sys.exit(1)
except OSError: sys.exit(0)
PY
}
port_libre() { local p="$1"; while port_occupe "$p"; do p=$((p + 1)); done; echo "$p"; }
port_valide() {   # $1 = port demandé, $2 = port actuel de l'appli (autorisé même s'il est occupé par elle)
  local p="$1"
  [[ "$p" =~ ^[0-9]+$ ]] && (( p >= 1024 && p <= 65535 )) || { echo -e "      ${R}Port invalide : choisis un nombre entre 1024 et 65535.${N}" >&2; return 1; }
  [[ "$p" == "${2:-}" ]] && return 0
  if port_occupe "$p"; then
    local qui; qui="$(ss -Hltnp "sport = :$p" 2>/dev/null | grep -o 'users:(("[^"]*' | head -1 | cut -d'"' -f2 || true)"
    echo -e "      ${R}Le port $p est déjà utilisé${qui:+ par « $qui »}. Choisis-en un autre.${N}" >&2; return 1
  fi
}
choisir_port() {  # $1 = valeur proposée, $2 = port actuel
  local p
  if [[ -n "$PORT_ARG" ]]; then port_valide "$PORT_ARG" "${2:-}" || stop "port $PORT_ARG refusé"; echo "$PORT_ARG"; return; fi
  while true; do
    p="$(demander "Port d'écoute (1024 à 65535)" "$1")"
    port_valide "$p" "${2:-}" && { echo "$p"; return; }
  done
}

# ------------------------------------------------------------- options
MODE=""; PORT_ARG=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --mode) MODE="${2:-}"; shift 2 ;;
    --mode=*) MODE="${1#--mode=}"; shift ;;
    --port) PORT_ARG="${2:-}"; shift 2 ;;
    --port=*) PORT_ARG="${1#--port=}"; shift ;;
    -h|--aide|--help) sed -n '3,10p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) stop "option inconnue : $1 (voir : bash install.sh --aide)" ;;
  esac
done
[[ -z "$MODE" || "$MODE" == systeme || "$MODE" == docker ]] || stop "--mode doit valoir « systeme » ou « docker »"

[[ $EUID -eq 0 ]] || stop "lance ce script avec sudo : sudo bash install.sh"
SRC="$(cd "$(dirname "$0")" && pwd)"
[[ -f "$SRC/app/main.py" ]] || stop "lance le script depuis le dossier du dépôt"
command -v python3 >/dev/null || stop "python3 est introuvable (sudo apt install python3)"
command -v curl >/dev/null || paquets curl || stop "impossible d'installer curl"

# emplacements
APP=/opt/codexyon; DATA=/var/lib/codexyon; ETC=/etc/codexyon      # service Linux
SERVICE=/etc/systemd/system/codexyon.service; COMPTE=codexyon
DOCK=/opt/codexyon-docker                                            # Docker
UID_CONTENEUR=10001

banniere

# ------------------------------------------------------------- mode
if [[ -z "$MODE" ]]; then
  if   [[ -f "$ETC/config.json" ]];         then MODE=systeme; info "Installation existante trouvée (service Linux) : mise à jour."
  elif [[ -f "$DOCK/config/config.json" ]]; then MODE=docker;  info "Installation existante trouvée (Docker) : mise à jour."
  else
    echo "  Comment veux-tu installer Codexyon ?"
    echo
    echo -e "    ${B}1${N}  Service Linux ${G}(sans Docker)${N}"
    echo -e "       ${G}Python + systemd. Le plus léger, idéal sur une VM ou un serveur dédié.${N}"
    echo
    echo -e "    ${B}2${N}  Docker"
    echo -e "       ${G}Un conteneur isolé. Pratique si le serveur fait déjà tourner Docker.${N}"
    echo
    while true; do
      c="$(demander "Ton choix (1 ou 2)" "1")"
      case "$c" in 1) MODE=systeme; break ;; 2) MODE=docker; break ;; *) echo -e "      ${R}Réponds 1 ou 2.${N}" ;; esac
    done
  fi
fi
if [[ $MODE == systeme ]]; then TOTAL=7; CFG="$ETC/config.json"; SAUV_CONF="$ETC/sauvegarde.conf"; DONNEES="$DATA"
else TOTAL=6; CFG="$DOCK/config/config.json"; SAUV_CONF="$DOCK/sauvegarde.conf"; DONNEES="$DOCK/data"; fi
[[ -f "$CFG" ]] && NOUVELLE=0 || NOUVELLE=1

# ------------------------------------------------------------- questions (communes aux deux modes)
ecrire_config() {   # $1 fichier, $2 port d'écoute de l'appli, $3 dossier des données, $4 fichier de clé
  NOM="$NOM" COULEUR="$COULEUR" ADMIN_ID="$ADMIN_ID" python3 - "$@" <<'PY'
import json, os, sys
f, port, donnees, cle = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
e = os.environ
cfg = {
  "nom": e["NOM"], "couleur": e["COULEUR"], "port": port, "donnees": donnees, "fichier_cle": cle,
  "reseaux_autorises": ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8", "::1/128", "fc00::/7"],
  "proxys_de_confiance": [], "cookie_securise": False,
  "admin_principal": {"identifiant": e["ADMIN_ID"]},
  "mots_de_passe": {"longueur_min": 12},
}
fd = os.open(f, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o640)
with os.fdopen(fd, "w") as h: json.dump(cfg, h, ensure_ascii=False, indent=2)
PY
}
lire_json() { python3 -c "import json,sys;d=json.load(open(sys.argv[1]));print(eval(sys.argv[2]))" "$1" "$2"; }

etape "Configuration"
if [[ $NOUVELLE == 0 ]]; then
  ok "Configuration existante conservée : $CFG"
  if [[ $MODE == systeme ]]; then ACTUEL="$(lire_json "$CFG" "d.get('port',8086)")"
  else ACTUEL="$(sed -n 's/^CODEX_PORT=//p' "$DOCK/.env" 2>/dev/null | head -1)"; ACTUEL="${ACTUEL:-8086}"; fi
  echo "      Port actuel : $ACTUEL (Entrée pour le garder)"
  PORT="$(choisir_port "$ACTUEL" "$ACTUEL")"
  [[ "$PORT" == "$ACTUEL" ]] || info "Le port passera de $ACTUEL à $PORT."
  ADMIN_ID="$(lire_json "$CFG" "d.get('admin_principal',{}).get('identifiant','admin')")"
  if [[ $MODE == systeme ]]; then FICHIER_ADMIN="$DATA/admin.json"; else FICHIER_ADMIN="$DOCK/data/admin.json"; fi
  if [[ ! -f "$FICHIER_ADMIN" ]]; then   # installation précédente interrompue avant la création du compte
    info "Le compte administrateur « $ADMIN_ID » n'existe pas encore."
    while true; do
      S1="$(secret "Mot de passe de « $ADMIN_ID » (12 caractères minimum)")"
      S2="$(secret "Confirme")"
      [[ "$S1" == "$S2" && ${#S1} -ge 12 ]] && break
      echo -e "      ${R}Mots de passe différents ou trop courts.${N}"
    done
  fi
else
  echo -e "      ${G}Entrée = valeur proposée. Tout reste modifiable ensuite dans $CFG.${N}"
  NOM="$(demander "Nom de l'application (affiché aux utilisateurs)" "Codexyon")"
  PROPOSE="$(port_libre 8086)"
  [[ "$PROPOSE" == 8086 ]] || info "Le port 8086 est déjà pris sur ce serveur : je propose $PROPOSE."
  PORT="$(choisir_port "$PROPOSE" "")"
  COULEUR="$(demander "Couleur principale (hexadécimal)" "#7ea6ff")"
  [[ "$COULEUR" =~ ^#[0-9a-fA-F]{6}$ ]] || { info "Couleur invalide, couleur par défaut utilisée"; COULEUR="#7ea6ff"; }
  echo
  echo -e "      ${B}Compte administrateur principal${N} ${G}(il sert à créer les comptes dans « Utilisateurs »)${N}"
  ADMIN_ID="$(demander "Identifiant" "admin")"
  [[ "$ADMIN_ID" =~ ^[a-zA-Z0-9][a-zA-Z0-9._-]{1,63}$ ]] || stop "identifiant invalide : $ADMIN_ID"
  while true; do
    S1="$(secret "Mot de passe de « $ADMIN_ID » (12 caractères minimum)")"
    S2="$(secret "Confirme")"
    [[ "$S1" == "$S2" && ${#S1} -ge 12 ]] && break
    echo -e "      ${R}Mots de passe différents ou trop courts.${N}"
  done
fi

# ------------------------------------------------------------- sauvegarde automatique (questions)
question_sauvegarde() {   # $1 = réponse proposée (o/n), ou « modifier » pour passer directement aux réglages
  local r=o
  if [[ "${1:-o}" != modifier ]]; then
    echo
    echo -e "      ${B}Sauvegarde locale${N} ${G}(facultatif) : chaque nuit, une archive des données dans un dossier de ce serveur.${N}"
    echo -e "      ${G}Inutile si l'entreprise sauvegarde déjà ce serveur. Une copie vers un partage Windows ou Samba${N}"
    echo -e "      ${G}se règle aussi plus tard dans l'appli : Paramètres, onglet Sauvegarde.${N}"
    r="$(demander "Activer la sauvegarde locale ? (o/n)" "${1:-n}")"
  fi
  if [[ ! "$r" =~ ^[oOyY] ]]; then SAUV_ACTIVE=0; return; fi
  SAUV_ACTIVE=1
  while true; do
    SAUV_DOSSIER="$(demander "Dossier des sauvegardes (idéalement un autre disque ou un partage réseau monté)" "${SAUV_DOSSIER:-/var/backups/codexyon}")"
    SAUV_DOSSIER="${SAUV_DOSSIER%/}"
    if [[ "$SAUV_DOSSIER" != /* ]]; then echo -e "      ${R}Donne un chemin complet, qui commence par /.${N}"
    elif [[ "$SAUV_DOSSIER/" == "$DONNEES/"* ]]; then echo -e "      ${R}Pas dans le dossier des données lui-même : choisis un autre dossier.${N}"
    elif [[ ! "$SAUV_DOSSIER" =~ ^[A-Za-z0-9._/@+-]+$ ]]; then echo -e "      ${R}Évite les espaces et les caractères spéciaux dans le chemin.${N}"
    else break; fi
  done
  while true; do
    SAUV_HEURE="$(demander "Heure de la sauvegarde (HH:MM)" "${SAUV_HEURE:-02:30}")"
    [[ "$SAUV_HEURE" =~ ^([01][0-9]|2[0-3]):[0-5][0-9]$ ]] && break
    echo -e "      ${R}Format attendu : 02:30, 23:15…${N}"
  done
  while true; do
    SAUV_JOURS="$(demander "Nombre de jours de sauvegardes à garder" "${SAUV_JOURS:-14}")"
    [[ "$SAUV_JOURS" =~ ^[0-9]+$ ]] && (( SAUV_JOURS >= 1 && SAUV_JOURS <= 365 )) && break
    echo -e "      ${R}Un nombre entre 1 et 365.${N}"
  done
}
SAUV_ACTIVE=""
if [[ -f "$SAUV_CONF" ]]; then
  reglage() { sed -n "s/^$1=//p" "$SAUV_CONF" | head -n 1; }
  SAUV_ACTIVE="$(reglage ACTIVE)"; SAUV_DOSSIER="$(reglage DOSSIER)"
  SAUV_HEURE="$(reglage HEURE)"; SAUV_HEURE="${SAUV_HEURE:-02:30}"; SAUV_JOURS="$(reglage JOURS)"; SAUV_JOURS="${SAUV_JOURS:-14}"
  echo
  if [[ "$SAUV_ACTIVE" == 1 ]]; then
    echo -e "      ${B}Sauvegarde locale${N} : chaque nuit à $SAUV_HEURE vers $SAUV_DOSSIER, $SAUV_JOURS jours gardés"
    r="$(demander "Garder ces réglages ? (o = garder, m = modifier, n = désactiver)" "o")"
    case "$r" in [mM]*) question_sauvegarde modifier ;; [nN]*) SAUV_ACTIVE=0 ;; *) ;; esac
  else
    echo -e "      ${B}Sauvegarde locale${N} : désactivée"
    question_sauvegarde n
  fi
else
  question_sauvegarde n
fi

attendre() {   # attend que l'appli réponde sur le port
  for _ in $(seq 1 40); do
    grep -q connecte <<<"$(curl -s "http://127.0.0.1:$PORT/api/session" || true)" && return 0
    sleep 1
  done
  return 1
}

# =====================================================================
#  MODE 1 : service Linux (systemd)
# =====================================================================
# Python 3.11 ou plus : celui du système s'il convient, sinon python3.13 / 3.12 / 3.11, sinon on l'installe
trouver_python() {
  local p
  for p in python3 python3.13 python3.12 python3.11; do
    command -v "$p" >/dev/null && "$p" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null && { echo "$p"; return 0; }
  done
  return 1
}
preparer_python() {
  if ! PY="$(trouver_python)"; then
    info "Python $(python3 -c 'import platform;print(platform.python_version())') est trop ancien : il faut Python 3.11 ou plus. Installation de Python 3.11…"
    [[ $APT_MAJ == 1 ]] || { apt-get update -qq >/dev/null 2>&1 || true; APT_MAJ=1; }
    if paquet_existe python3.11-venv; then
      paquets python3.11 python3.11-venv || stop "l'installation de Python 3.11 a échoué"
      PY=python3.11
    else
      stop "Python 3.11 n'est pas disponible dans les paquets de ce système.
   Deux solutions : mettre le système à jour (Debian 12, Ubuntu 24.04), ou installer en Docker :
   sudo bash install.sh --mode docker"
    fi
  fi
  if ! "$PY" -c "import ensurepip, venv" 2>/dev/null; then   # module venv absent (paquet séparé sur Debian/Ubuntu)
    local paquet="$PY-venv"; [[ "$PY" == python3 ]] && paquet=python3-venv
    paquets "$paquet" || stop "impossible d'installer $paquet"
  fi
  ok "$("$PY" -c 'import platform;print("Python", platform.python_version())')"
}

installer_systeme() {
  etape "Paquets et compte dédié"
  preparer_python
  id "$COMPTE" >/dev/null 2>&1 || useradd --system --home-dir "$DATA" --shell /usr/sbin/nologin "$COMPTE"
  install -d -o root -g "$COMPTE" -m 750 "$ETC"
  install -d -o "$COMPTE" -g "$COMPTE" -m 700 "$DATA"
  install -d -o root -g root -m 755 "$APP"
  ok "Compte système « $COMPTE » (sans connexion possible)"

  etape "Application"
  rm -rf "$APP/app.nouveau"; cp -R "$SRC/app" "$APP/app.nouveau"
  find "$APP/app.nouveau" -name '__pycache__' -prune -exec rm -rf {} +
  rm -rf "$APP/app.ancien"; [[ -d "$APP/app" ]] && mv "$APP/app" "$APP/app.ancien"
  mv "$APP/app.nouveau" "$APP/app"; chown -R root:root "$APP/app"; chmod -R a+rX,go-w "$APP/app"
  # environnement Python : recréé s'il a été fait avec une version trop ancienne (ex. installation précédente ratée)
  if [[ -x "$APP/venv/bin/python" ]] && ! "$APP/venv/bin/python" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
    rm -rf "$APP/venv"
  fi
  [[ -x "$APP/venv/bin/python" ]] || "$PY" -m venv "$APP/venv"
  info "Téléchargement des dépendances Python (1 à 2 minutes, rien à faire)…"
  "$APP/venv/bin/pip" install -q --upgrade pip >/dev/null
  "$APP/venv/bin/pip" install -q -r "$SRC/requirements.txt" || stop "l'installation des dépendances Python a échoué (le serveur a-t-il accès à Internet ?)"
  ok "Application et dépendances Python installées"

  etape "Fichiers de configuration"
  [[ $NOUVELLE == 1 ]] && ecrire_config "$CFG" "$PORT" "$DATA" "$ETC/cle-donnees"
  if [[ $NOUVELLE == 0 ]]; then
    python3 - "$CFG" "$PORT" <<'PY'
import json, sys
f, p = sys.argv[1], int(sys.argv[2])
c = json.load(open(f, encoding="utf-8")); c["port"] = p
open(f, "w", encoding="utf-8").write(json.dumps(c, ensure_ascii=False, indent=2))
PY
  fi
  chown root:"$COMPTE" "$CFG"; chmod 640 "$CFG"
  CODEX_CONFIG="$CFG" CODEX_ADMIN_MDP="${S1:-}" "$APP/venv/bin/python" "$APP/app/main.py" --initialiser > /tmp/codexyon-init.log 2>&1 \
    || { cat /tmp/codexyon-init.log >&2; stop "la création de la clé ou du compte administrateur a échoué"; }
  sed 's/^/      ✔ /' /tmp/codexyon-init.log; rm -f /tmp/codexyon-init.log
  unset S1 S2
  chown root:"$COMPTE" "$ETC/cle-donnees"; chmod 640 "$ETC/cle-donnees"
  chown -R "$COMPTE:$COMPTE" "$DATA"
  ok "Droits appliqués (configuration et clé lisibles par le service seulement)"

  etape "Service"
  cat > "$SERVICE" <<UNIT
[Unit]
Description=Codexyon (documentation technique)
After=network-online.target
Wants=network-online.target

[Service]
User=$COMPTE
Group=$COMPTE
Environment=CODEX_CONFIG=$CFG
ExecStart=$APP/venv/bin/python $APP/app/main.py
Restart=on-failure
RestartSec=5
NoNewPrivileges=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectSystem=strict
ProtectHome=yes
ReadWritePaths=$DATA
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictSUIDSGID=yes
LockPersonality=yes
CapabilityBoundingSet=
UMask=0077

[Install]
WantedBy=multi-user.target
UNIT
  systemctl daemon-reload
  systemctl enable -q codexyon
  systemctl restart codexyon
  ok "Service « codexyon » activé au démarrage"

  etape "Vérification"
  attendre || stop "le service ne répond pas. Regarde : journalctl -u codexyon -n 50"
  ok "L'application répond sur le port $PORT"
}

# =====================================================================
#  Sauvegarde automatique (les deux modes) : minuteur systemd sur le serveur
# =====================================================================
installer_sauvegarde() {
  etape "Sauvegarde locale"
  install -m 755 "$SRC/deploiement/sauvegarde.sh" /usr/local/sbin/codexyon-sauvegarde
  install -m 755 "$SRC/deploiement/restaurer.sh" /usr/local/sbin/codexyon-restaurer
  ( umask 077; cat > "$SAUV_CONF" <<CONF
# Réglages de la sauvegarde automatique (écrits par install.sh ; relance-le pour les changer)
ACTIVE=$SAUV_ACTIVE
MODE=$MODE
DONNEES=$DONNEES
DOSSIER=${SAUV_DOSSIER:-/var/backups/codexyon}
HEURE=${SAUV_HEURE:-02:30}
JOURS=${SAUV_JOURS:-14}
DOCK=$DOCK
CONF
  )
  if [[ "$SAUV_ACTIVE" != 1 ]]; then
    systemctl disable --now codexyon-sauvegarde.timer >/dev/null 2>&1 || true
    info "Pas de sauvegarde locale (relance le script pour l'activer). Sauvegarde vers un partage réseau : Paramètres > Sauvegarde."
    return
  fi
  cat > /etc/systemd/system/codexyon-sauvegarde.service <<UNIT
[Unit]
Description=Sauvegarde de Codexyon

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/codexyon-sauvegarde $SAUV_CONF
Nice=10
IOSchedulingClass=idle
NoNewPrivileges=yes
PrivateTmp=yes
UNIT
  cat > /etc/systemd/system/codexyon-sauvegarde.timer <<UNIT
[Unit]
Description=Sauvegarde de Codexyon chaque nuit

[Timer]
OnCalendar=*-*-* $SAUV_HEURE:00
Persistent=true
RandomizedDelaySec=300

[Install]
WantedBy=timers.target
UNIT
  systemctl daemon-reload
  systemctl enable --now codexyon-sauvegarde.timer >/dev/null 2>&1 || stop "impossible d'activer le minuteur de sauvegarde"
  ok "Sauvegarde chaque nuit à $SAUV_HEURE vers $SAUV_DOSSIER ($SAUV_JOURS jours gardés)"
  local sortie
  sortie="$(/usr/local/sbin/codexyon-sauvegarde "$SAUV_CONF" 2>&1)" || stop "la première sauvegarde a échoué : $sortie"
  ok "Sauvegarde de contrôle faite : $(basename "$(sed -n 's/^Sauvegarde faite : \([^ ]*\).*/\1/p' <<<"$sortie")")"
}

arbre_sauvegarde() {
  [[ "$SAUV_ACTIVE" == 1 ]] || return 0
  branche "" "$SAUV_DOSSIER/"
  branche "└── " "codexyon-AAAA-MM-JJ…" "une archive par nuit, $SAUV_JOURS jours gardés"
}

arbre_systeme() {
  echo -e "  ${B}Ce qui a été installé${N}"
  echo
  branche "" "$APP/"
  branche "├── " "app/"              "l'application"
  branche "├── " "app.ancien/"       "version précédente (retour arrière)"
  branche "└── " "venv/"             "Python et ses dépendances"
  branche "" "$ETC/"
  branche "├── " "config.json"       "nom, port, couleur, options"
  branche "└── " "cle-donnees"       "clé de chiffrement  ← à sauvegarder à part"
  branche "" "$DATA/"
  branche "├── " "memos.enc"         "mémos chiffrés (+ 20 versions)"
  branche "├── " "images/"           "images des mémos (chiffrées)"
  branche "├── " "utilisateurs.json" "comptes (mots de passe hachés)"
  branche "├── " "admin.json"        "compte administrateur principal"
  branche "└── " "audit.log"         "journal d'activité"
  branche "" "$SERVICE"
  arbre_sauvegarde
}

# =====================================================================
#  MODE 2 : Docker
# =====================================================================
JOURNAL=/tmp/codexyon-install.log
docker_cmd() {    # $1 = message d'erreur ; la suite = commande lancée dans $DOCK, sortie dans le journal
  local msg="$1"; shift
  if ! ( cd "$DOCK" && "$@" ) >>"$JOURNAL" 2>&1; then
    echo -e "\n${G}--- fin du journal ($JOURNAL) ---${N}" >&2; tail -n 15 "$JOURNAL" >&2
    stop "$msg"
  fi
}
installer_docker() {
  : > "$JOURNAL"; chmod 600 "$JOURNAL"
  etape "Docker"
  if ! command -v docker >/dev/null || ! docker compose version >/dev/null 2>&1; then
    info "Docker (avec « docker compose ») n'est pas installé sur ce serveur."
    r="$(demander "L'installer maintenant avec le script officiel de Docker ? (o/n)" "o")"
    [[ "$r" =~ ^[oOyY] ]] || stop "Docker est nécessaire pour ce mode. Relance le script et choisis « Service Linux »."
    info "Installation de Docker (1 à 3 minutes)…"
    curl -fsSL https://get.docker.com | sh >/dev/null 2>&1 || stop "l'installation de Docker a échoué"
  fi
  docker info >/dev/null 2>&1 || systemctl start docker
  docker info >/dev/null 2>&1 || stop "le service Docker ne démarre pas (systemctl status docker)"
  ok "$(docker --version | cut -d, -f1) · $(docker compose version --short 2>/dev/null | sed 's/^/compose /')"

  etape "Fichiers"
  install -d -m 755 "$DOCK"
  rm -rf "$DOCK/app" "$DOCK/deploiement"
  cp -R "$SRC/app" "$SRC/deploiement" "$DOCK/"
  cp "$SRC/Dockerfile" "$SRC/docker-compose.yml" "$SRC/requirements.txt" "$SRC/.dockerignore" "$DOCK/"
  find "$DOCK/app" -name '__pycache__' -prune -exec rm -rf {} +
  install -d -m 700 "$DOCK/config" "$DOCK/data"
  [[ $NOUVELLE == 1 ]] && ecrire_config "$CFG" 8086 /data /config/cle-donnees
  ( umask 077; printf '# Port publié sur le serveur (modifié par install.sh)\nCODEX_PORT=%s\n' "$PORT" > "$DOCK/.env" )
  chown -R "$UID_CONTENEUR:$UID_CONTENEUR" "$DOCK/config" "$DOCK/data"
  ok "Sources de l'image, configuration et données dans $DOCK"

  etape "Image"
  info "Construction de l'image (1 à 3 minutes la première fois)…"
  docker_cmd "la construction de l'image a échoué (le serveur a-t-il accès à Internet ?)" docker compose build
  ok "Image « codexyon » construite"

  etape "Démarrage"
  if [[ ! -f "$DOCK/data/admin.json" ]]; then
    # le mot de passe passe par l'environnement d'un conteneur temporaire : il n'est écrit nulle part
    CODEX_ADMIN_MDP="${S1:-}" docker_cmd "la création de la clé et du compte administrateur a échoué" \
      docker compose run --rm --no-deps -e CODEX_ADMIN_MDP --entrypoint python codexyon /opt/codexyon/app/main.py --initialiser
    ok "Clé de données et compte administrateur « $ADMIN_ID » créés"
  fi
  unset S1 S2
  docker_cmd "le conteneur ne démarre pas : cd $DOCK && docker compose logs" docker compose up -d --remove-orphans
  attendre || stop "l'application ne répond pas. Regarde : cd $DOCK && docker compose logs"
  ok "Conteneur « codexyon » démarré, redémarrage automatique activé"
  ok "L'application répond sur le port $PORT"
}

arbre_docker() {
  echo -e "  ${B}Ce qui a été installé${N}"
  echo
  branche "" "$DOCK/"
  branche "├── " "docker-compose.yml" "le conteneur et ses protections"
  branche "├── " ".env"               "port publié ($PORT)"
  branche "├── " "Dockerfile"         "recette de l'image"
  branche "├── " "app/"               "l'application (copiée dans l'image)"
  branche "├── " "config/"
  branche "│   ├── " "config.json"    "nom, couleur, options"
  branche "│   └── " "cle-donnees"    "clé de chiffrement  ← à sauvegarder à part"
  branche "└── " "data/"
  branche "    ├── " "memos.enc"      "mémos chiffrés (+ 20 versions)"
  branche "    ├── " "images/"        "images des mémos (chiffrées)"
  branche "    ├── " "utilisateurs.json" "comptes (mots de passe hachés)"
  branche "    ├── " "admin.json"     "compte administrateur principal"
  branche "    └── " "audit.log"      "journal d'activité"
  arbre_sauvegarde
}

# =====================================================================
if [[ $MODE == systeme ]]; then installer_systeme; else installer_docker; fi
installer_sauvegarde

IP="$(hostname -I 2>/dev/null | awk '{print $1}')"; IP="${IP:-IP-DU-SERVEUR}"
ADMIN_ID="$(lire_json "$CFG" "d.get('admin_principal',{}).get('identifiant','admin')")"

echo
echo -e "${V}  ╭──────────────────────────────────────────────────────╮${N}"
ligne_boite "Codexyon est prêt"
ligne_boite ""
ligne_boite "Adresse         http://$IP:$PORT"
ligne_boite "Administrateur  $ADMIN_ID"
ligne_boite "Mode            $([[ $MODE == systeme ]] && echo "service Linux (systemd)" || echo "Docker")"
echo -e "${V}  ╰──────────────────────────────────────────────────────╯${N}"
echo
if [[ $MODE == systeme ]]; then arbre_systeme; else arbre_docker; fi
echo
echo -e "  ${B}Commandes utiles${N}"
echo
[[ $MODE == docker ]] && LARG=50 || LARG=42
if [[ $MODE == systeme ]]; then
  branche "" "systemctl status codexyon"      "état du service"
  branche "" "journalctl -u codexyon -f"      "journaux en direct"
  branche "" "sudo systemctl restart codexyon" "après une modification de config.json"
else
  branche "" "cd $DOCK && docker compose ps"      "état du conteneur"
  branche "" "cd $DOCK && docker compose logs -f" "journaux en direct"
  branche "" "cd $DOCK && docker compose restart" "après une modification de config.json"
fi
if [[ "$SAUV_ACTIVE" == 1 ]]; then
  branche "" "sudo systemctl start codexyon-sauvegarde" "sauvegarder tout de suite"
  branche "" "sudo codexyon-restaurer"                "lister et restaurer une sauvegarde"
fi
branche "" "sudo bash install.sh"                 "mise à jour (depuis le dossier du dépôt)"
echo
echo -e "  ${J}Prochaine étape :${N} connecte-toi avec « $ADMIN_ID » et crée les comptes dans Paramètres > Utilisateurs."
if command -v ufw >/dev/null && grep -q "Status: active" <<<"$(ufw status 2>/dev/null)"; then
  echo -e "  ${J}Pare-feu ufw actif :${N} sudo ufw allow from 192.168.0.0/16 to any port $PORT proto tcp"
fi
if [[ "$SAUV_ACTIVE" == 1 ]]; then
  echo -e "  ${J}Important :${N} la clé de chiffrement n'est pas dans les sauvegardes. Garde une copie de"
  echo -e "  $( [[ $MODE == systeme ]] && echo "$ETC/cle-donnees" || echo "$DOCK/config/cle-donnees") dans ton coffre de mots de passe : sans elle, les sauvegardes sont illisibles."
fi
echo -e "  ${J}Avant d'ouvrir l'accès :${N} mets un reverse proxy HTTPS devant (docs/installation.md)."
echo
