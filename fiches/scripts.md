=== scr-bash | Bash : mémo de script | Structure sûre, variables, tests, boucles, fonctions | bash, shell, script

## Modèle de départ

```bash
#!/usr/bin/env bash
set -euo pipefail                 # arrêt sur erreur, variable non définie ou erreur dans un tube
IFS=$'\n\t'

LOG="/var/log/monscript.log"
log() { echo "$(date '+%F %T') $*" | tee -a "$LOG"; }
erreur() { log "ERREUR : $*"; exit 1; }
trap 'erreur "ligne $LINENO"' ERR

[[ $EUID -eq 0 ]] || erreur "lance ce script avec sudo"
[[ $# -ge 1 ]] || { echo "Usage : $0 <dossier>"; exit 2; }

DOSSIER="$1"
[[ -d "$DOSSIER" ]] || erreur "$DOSSIER n'existe pas"
log "Début sur $DOSSIER"
```

## Commandes

```bash
NOM="srv01"; echo "${NOM}-log"            # variable (toujours entre guillemets à l'usage)
RESULTAT=$(hostname)                       # sortie d'une commande
echo "${VAR:-valeur_par_defaut}"
if [[ -f /etc/os-release ]]; then echo ok; fi
[[ "$a" == "$b" ]] ; [[ $n -gt 10 ]] ; [[ -z "$vide" ]]
for f in /var/log/*.log; do echo "$f"; done
while read -r ligne; do echo "$ligne"; done < liste.txt
case "$1" in start) echo go;; stop) echo stop;; *) echo "?";; esac
fonction() { local x="$1"; echo "$x"; }
```

```bash
bash -n script.sh                          # vérifier la syntaxe
bash -x script.sh                          # exécuter en affichant chaque commande
shellcheck script.sh                       # détecter les erreurs courantes (paquet shellcheck)
```

## Bonnes pratiques

- `set -euo pipefail` en tête de chaque script.
- **Guillemets** autour des variables (`"$fichier"`) : sinon les espaces dans les noms cassent tout.
- Passe tes scripts dans **shellcheck**.
- Pas de mot de passe dans le script : fichier séparé en `chmod 600`, ou variable d'environnement.
- Un mode « simulation » (`--dry-run`) pour les scripts qui suppriment ou modifient.
- Commente le **pourquoi**, pas le quoi.

=== scr-powershell | PowerShell : mémo de script | Paramètres, erreurs, boucles, journalisation | powershell, script, ps1

## Modèle de départ

```powershell
#Requires -Version 5.1
[CmdletBinding(SupportsShouldProcess)]
param(
    [Parameter(Mandatory)][string]$Dossier,
    [int]$Jours = 30
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$Journal = "C:\Scripts\Logs\nettoyage_$(Get-Date -Format yyyyMMdd).log"
function Write-Journal($Message) { "$(Get-Date -Format s) $Message" | Tee-Object -FilePath $Journal -Append }

try {
    Get-ChildItem $Dossier -File -Recurse |
      Where-Object LastWriteTime -lt (Get-Date).AddDays(-$Jours) |
      ForEach-Object {
          if ($PSCmdlet.ShouldProcess($_.FullName, "Supprimer")) {
              Remove-Item $_.FullName
              Write-Journal "Supprimé : $($_.FullName)"
          }
      }
}
catch {
    Write-Journal "ERREUR : $($_.Exception.Message)"
    exit 1
}
```

Lancer en simulation : `.\nettoyage.ps1 -Dossier D:\Temp -WhatIf`

## Commandes

```powershell
$liste = @('srv01','srv02') ; $table = @{ Nom='srv01'; Ip='10.0.0.5' }
foreach ($s in $liste) { Test-Connection $s -Count 1 -Quiet }
[pscustomobject]@{ Nom=$env:COMPUTERNAME; Date=Get-Date } | Export-Csv rapport.csv -NoTypeInformation -Append
$cred = Get-Credential ; $cred | Export-Clixml cred.xml     # chiffré pour CET utilisateur sur CETTE machine
Install-Module PSScriptAnalyzer ; Invoke-ScriptAnalyzer .\script.ps1
```

## Bonnes pratiques

- `[CmdletBinding(SupportsShouldProcess)]` : ton script gagne `-WhatIf` et `-Confirm` gratuitement.
- `$ErrorActionPreference = 'Stop'` + `try / catch` : sinon les erreurs passent sans arrêter le script.
- Jamais de mot de passe en clair : `Get-Credential`, `Export-Clixml`, ou le module SecretManagement.
- Verbes approuvés pour tes fonctions (`Get-Verb`) : `Get-`, `Set-`, `New-`, `Remove-`.
- Analyse avec **PSScriptAnalyzer** avant de mettre en production.

=== scr-python | Python pour l'administration | Fichiers, commandes système, HTTP, CSV et JSON | python, script, automatisation

## Commandes

```bash
python3 -m venv venv && source venv/bin/activate       # environnement isolé
pip install requests
python3 -m http.server 8000                            # partager un dossier en HTTP (temporairement)
python3 -m json.tool fichier.json                      # afficher un JSON lisiblement
```

```python
#!/usr/bin/env python3
import csv, json, subprocess, sys
from pathlib import Path

# Commande système (liste d'arguments : pas d'injection shell)
r = subprocess.run(["df", "-h", "/"], capture_output=True, text=True, check=True)
print(r.stdout)

# Fichiers
for f in Path("/var/log").glob("*.log"):
    print(f.name, f.stat().st_size)

# CSV
with open("serveurs.csv", newline="", encoding="utf-8") as fh:
    for ligne in csv.DictReader(fh):
        print(ligne["nom"], ligne["ip"])

# JSON et HTTP
import requests
rep = requests.get("https://api.exemple.fr/etat", timeout=10)
rep.raise_for_status()
print(json.dumps(rep.json(), indent=2, ensure_ascii=False))
```

## Bonnes pratiques

- Un **venv** par projet ; liste des dépendances dans `requirements.txt`.
- `subprocess.run([...])` avec une liste, jamais `shell=True` avec des données venues de l'extérieur.
- Toujours un `timeout` sur les requêtes réseau.
- Secrets dans des variables d'environnement ou un fichier protégé, pas dans le code.
- `logging` plutôt que des `print` pour les scripts planifiés.

=== scr-regex | Expressions régulières | Les motifs utiles en administration | regex, grep, sed

| Motif | Sens |
|---|---|
| `.` | n'importe quel caractère |
| `^` / `$` | début / fin de ligne |
| `*` `+` `?` | 0 ou plus / 1 ou plus / 0 ou 1 |
| `{3}` `{2,5}` | exactement 3 / de 2 à 5 |
| `[abc]` `[^abc]` | un de ces caractères / aucun |
| `\d` `\w` `\s` | chiffre / lettre-chiffre-_ / espace (grep -P) |
| `(a\|b)` | a ou b |
| `\b` | limite de mot |

## Commandes

```bash
grep -E "^[0-9]{1,3}(\.[0-9]{1,3}){3}$" fichier                 # lignes qui sont des IPv4
grep -oE "([0-9]{1,3}\.){3}[0-9]{1,3}" /var/log/auth.log | sort | uniq -c | sort -rn | head   # IP les plus présentes
grep -P "Failed password for (invalid user )?\w+" /var/log/auth.log
sed -i.bak 's/^#\?PermitRootLogin.*/PermitRootLogin no/' /etc/ssh/sshd_config   # remplacer (avec copie .bak)
sed -n '10,20p' fichier                                         # lignes 10 à 20
awk '{print $1}' access.log | sort | uniq -c | sort -rn | head  # première colonne la plus fréquente
```

```powershell
Select-String -Path *.log -Pattern '\b\d{1,3}(\.\d{1,3}){3}\b' -AllMatches
'srv-web-01' -match 'srv-(\w+)-(\d+)' ; $Matches[1]
```

## Bonnes pratiques

- Teste ta regex sur un échantillon avant de l'appliquer à des fichiers (`sed` sans `-i` d'abord).
- `sed -i.bak` garde une copie du fichier d'origine.
- Une regex illisible se commente, ou se découpe en plusieurs étapes.

=== scr-git | Git pour les admins | Versionner scripts et configurations | git, versionning

## Commandes

```bash
git init ; git clone https://exemple/depot.git
git status ; git diff
git add fichier ; git commit -m "Ajoute la règle pare-feu pour le VLAN 20"
git log --oneline --graph -20
git switch -c correctif-dns           # nouvelle branche
git pull --rebase ; git push
git restore fichier                   # annuler les modifs locales d'un fichier
git revert <commit>                   # annuler un commit déjà poussé (proprement)
git blame fichier                     # qui a modifié chaque ligne
```

`.gitignore` :

```
.env
*.key
*.pem
secrets/
__pycache__/
```

## Bonnes pratiques

- Versionne **scripts, configs et documentation** : tu sais qui a changé quoi, quand et pourquoi.
- Messages de commit qui disent **pourquoi** (« ouvre 443 pour le portail RH »).
- **Aucun secret** dans Git ; s'il y en a eu un, considère-le comme compromis et change-le (l'historique le garde).
- `git revert` plutôt que réécrire l'historique d'une branche partagée.
- Pour aller plus loin : `etckeeper` versionne automatiquement `/etc`.
