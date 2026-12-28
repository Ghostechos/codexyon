#!/usr/bin/env bash
# Reconstruit app/static/index.html et app/contenu/base.json à partir des fiches (dossier fiches/).
# À lancer après avoir modifié ou ajouté une fiche de base. Nécessite : python3 -m pip install markdown
set -euo pipefail
cd "$(dirname "$0")/.."
python3 outils/build.py
python3 outils/faire-app.py
python3 outils/entreprise.py build/app.html app/static/index.html
cp build/base.json app/contenu/base.json
echo "OK : app/static/index.html et app/contenu/base.json sont à jour"
