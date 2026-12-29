#!/usr/bin/env python3
"""Transforme la page de l'application (sortie de faire-app.py) en version entreprise :
nom configurable, connexion par identifiant + mot de passe, rôles, auteur des mémos, journal d'audit."""
import re, sys
from pathlib import Path

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
s = src.read_text(encoding="utf-8")

def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:80], s.count(a))
    s = s.replace(a, b)

# ---------------------------------------------------------------- nom et logo configurables
rep('<meta name="apple-mobile-web-app-title" content="Codexyon">', '<meta name="apple-mobile-web-app-title" content="__NOM_APPLI__">')
rep('<title>Codexyon</title>', '<title>__NOM_APPLI__</title>')
rep('<b>Codexyon</b></a>', '<b>__NOM_APPLI__</b></a>')
s = re.sub(r'<symbol id="logo" viewBox="0 0 32 32">.*?</symbol>',
           '<symbol id="logo" viewBox="0 0 32 32"><rect x="2" y="2" width="28" height="28" rx="8" style="fill:var(--accent)"/>'
           '<text x="16" y="22.2" text-anchor="middle" font-family="IBM Plex Sans,system-ui,sans-serif" font-weight="700" font-size="17" fill="#0d1117">__INITIALE__</text></symbol>', s, count=1, flags=re.S)
s = re.sub(r'<meta name="claude:search"[^>]*>\n?', "", s)

# ---------------------------------------------------------------- écran de connexion : identifiant + mot de passe
rep('''    <h1>Codexyon</h1>
    <p>Ta documentation est chiffrée. Entre ton mot de passe pour l'ouvrir.</p>
    <label class="field"><span>Mot de passe</span><input type="password" id="loginPw" required autocomplete="current-password"></label>''',
'''    <h1>__NOM_APPLI__</h1>
    <p id="loginAide">Connecte-toi avec le compte que ton administrateur t'a créé.</p>
    <label class="field"><span>Identifiant</span><input id="loginId" required autocomplete="username" autocapitalize="off" spellcheck="false" placeholder="prenom.nom"></label>
    <label class="field"><span>Mot de passe</span><input type="password" id="loginPw" required autocomplete="current-password"></label>''')
rep('<button class="primary" id="loginGo">Ouvrir</button>', '<button class="primary" id="loginGo">Se connecter</button>')

# ---------------------------------------------------------------- l'ancien dialogue « mot de passe » est remplacé (voir entreprise_utilisateurs.py)
s = re.sub(r'<div class="dlg" id="pwDlg".*?</form>\n</div>\n', "", s, count=1, flags=re.S)
rep('<button class="ibtn" id="pwBtn" title="Changer le mot de passe" aria-label="Changer le mot de passe"><svg><use href="#i-key"/></svg></button>', "")
rep('#pwBtn,#lockBtn{display:none}', '#lockBtn{display:none}')
a = s.index('$("#pwBtn").onclick'); fin = 'finally { $("#pwGo").disabled = false; }\n};\n'; b = s.index(fin, a) + len(fin)
s = s[:a] + s[b:]
rep('"X-Mnemo": "1"', '"X-Codex": "1"')
rep('url !== "/api/connexion" && url !== "/api/motdepasse"', 'url !== "/api/connexion"')

# ---------------------------------------------------------------- utilisateur connecté et rôles
rep('let D = {categories: [], fiches: [], glossaire: []};', '''let D = {categories: [], fiches: [], glossaire: []};
let MOI = null;
const ROLES = {lecteur: "Lecteur", redacteur: "Rédacteur", admin: "Administrateur", tout: "Tout"};
const ORDRE_ROLES = ["lecteur", "redacteur", "admin", "tout"];
const peut = role => MOI && ORDRE_ROLES.indexOf(MOI.role) >= ORDRE_ROLES.indexOf(role);
const peutGerer = role => MOI && (MOI.role === "tout" || !["admin", "tout"].includes(role));
const peutSupprimer = f => MOI && (peut("admin") || (MOI.role === "redacteur" && f.auteur === MOI.login));''')
rep('''sidebar = function(route){ sidebarBase(route);
  $("#side").insertAdjacentHTML("beforeend", `<div class="navgroup compte"><div class="navtitle">Compte</div>
    <button class="nav" type="button" onclick="document.body.classList.remove('menu');$('#pwBtn').click()"><svg><use href="#i-key"/></svg>Changer le mot de passe</button>
    <button class="nav" type="button" onclick="$('#lockBtn').click()"><svg><use href="#i-lock"/></svg>Se déconnecter</button></div>`);
};''', '''sidebar = function(route){ sidebarBase(route);
  if(!peut("redacteur")) $("#side").querySelector(".nav.new")?.remove();
  $("#side").insertAdjacentHTML("beforeend", `<div class="navgroup moi"><div class="navtitle">Connecté</div>
    <div class="who"><b>${esc(MOI?.nom || "")}</b><span>${esc(ROLES[MOI?.role] || "")}${MOI?.source === "principal" ? " (compte principal)" : ""}</span></div>
    ${peut("admin") ? `<a class="nav${route === "journal" ? " on" : ""}" href="#/journal"><svg><use href="#i-note"/></svg>Journal d'activité</a>` : ""}
    <button class="nav" type="button" onclick="$('#lockBtn').click()"><svg><use href="#i-lock"/></svg>Se déconnecter</button></div>`);
  const plus = document.querySelector('#tabbar a[data-r="nouveau"]'); if(plus) plus.hidden = !peut("redacteur");
};''')
rep('.compte{display:none}', '.who{display:flex;flex-direction:column;padding:4px 12px 10px}.who b{font-size:15px}.who span{font-size:13px;color:var(--faint)}\n.compte{display:none}')

# connexion / ouverture
rep('''  try { await api("POST", "/api/connexion", {mdp: $("#loginPw").value}); $("#loginPw").value = ""; $("#loginErr").textContent = ""; await ouvrir(); }''',
'''  try { const r = await api("POST", "/api/connexion", {identifiant: $("#loginId").value.trim(), mdp: $("#loginPw").value});
        MOI = r.utilisateur; $("#loginPw").value = ""; $("#loginErr").textContent = ""; await ouvrir(); }''')
rep('''function verrouiller(){
  D = {categories: [], fiches: [], glossaire: []}; indexer();''', '''function verrouiller(){
  MOI = null; D = {categories: [], fiches: [], glossaire: []}; indexer();''')
rep('''  $("#loginPw").value = ""; setTimeout(() => $("#loginPw").focus(), 50);''',
    '''  $("#loginPw").value = ""; setTimeout(() => ($("#loginId").value ? $("#loginPw") : $("#loginId")).focus(), 50);''')
rep('''api("GET", "/api/session").then(s => s.connecte ? ouvrir() : verrouiller()).catch(() => verrouiller());''',
'''api("GET", "/api/session").then(s => {
  if(s.connecte){ MOI = s.utilisateur; ouvrir(); }
  else verrouiller();
}).catch(() => verrouiller());''')

# ---------------------------------------------------------------- mémos d'équipe : textes, auteur, permissions
rep('<svg><use href="#i-note"/></svg>Mes mémos</a>\n', '<svg><use href="#i-note"/></svg>Mémos</a>\n')
rep('href="#/mesmemos"><svg><use href="#i-note"/></svg>Mes mémos<span class="n">', 'href="#/mesmemos"><svg><use href="#i-note"/></svg>Mémos de l\'équipe<span class="n">')
rep('<h2>Mes derniers mémos<a href="#/nouveau">+ Nouveau mémo</a></h2>', '<h2>Derniers mémos de l\'équipe${peut("redacteur") ? `<a href="#/nouveau">+ Nouveau mémo</a>` : ""}</h2>')
rep('''`<div class="vide">Aucun mémo pour l'instant : <a href="#/nouveau">crée le premier</a>.</div>`''',
    '''`<div class="vide">Aucun mémo pour l'instant${peut("redacteur") ? ` : <a href="#/nouveau">crée le premier</a>` : ""}.</div>`''')
rep('''<span class="perso-tag">Mon mémo</span>''', '''<span class="perso-tag">Mémo d’équipe</span>''')
rep('''${f.resume ? `<p class="r">${esc(f.resume)}</p>` : ""}''',
    '''${f.resume ? `<p class="r">${esc(f.resume)}</p>` : ""}${f.perso ? `<p class="auteur">Écrit par ${esc(f.auteur_nom || f.auteur || "?")}${f.modifie_par && f.modifie !== f.cree ? `, modifié le ${new Date(f.modifie * 1000).toLocaleDateString("fr-FR")} par ${esc(f.modifie_par)}` : ""}</p>` : ""}''')
rep('.perso-tag{', '.auteur{color:var(--faint);font-size:14px;margin:-4px 0 12px}\n.perso-tag{')
rep('''${f.perso ? `<a class="btn" href="#/modifier/${f.id}">Modifier</a><button class="btn danger" id="delBtn">Supprimer</button>` : ""}''',
    '''${f.perso && peut("redacteur") ? `<a class="btn" href="#/modifier/${f.id}">Modifier</a>` : ""}${f.perso && peutSupprimer(f) ? `<button class="btn danger" id="delBtn">Supprimer</button>` : ""}''')
rep('  if(f.perso) $("#delBtn").onclick = async () => {', '  if(f.perso && peutSupprimer(f)) $("#delBtn").onclick = async () => {')
rep('''<em>${r.f.perso ? "Mon mémo" : esc(CAT[r.f.cat].nom)}</em>''', '''<em>${r.f.perso ? "Mémo d'équipe" : esc(CAT[r.f.cat].nom)}</em>''')
rep('''<h1>Mes mémos</h1>
    <p>Tes fiches perso, chiffrées sur le NAS. Elles apparaissent aussi dans leur domaine, la recherche et l'index.</p></div>''',
    '''<h1>Mémos de l'équipe</h1>
    <p>Les fiches écrites par l'équipe, chiffrées sur le serveur. Elles apparaissent aussi dans leur domaine, la recherche et l'index.</p></div>''')
rep('''itemFiche(f, {extrait: "modifié le " + new Date(f.modifie * 1000).toLocaleDateString("fr-FR")})''',
    '''itemFiche(f, {extrait: esc(f.auteur_nom || "") + ", modifié le " + new Date(f.modifie * 1000).toLocaleDateString("fr-FR")})''')
rep('''`<div class="empty">Aucun mémo pour l'instant. <a href="#/nouveau">Crée le premier</a>.</div>`''',
    '''`<div class="empty">Aucun mémo pour l'instant.${peut("redacteur") ? ` <a href="#/nouveau">Crée le premier</a>.` : ""}</div>`''')
rep('''<a href="#/mesmemos">Mes mémos</a></div>''', '''<a href="#/mesmemos">Mémos de l'équipe</a></div>''')
rep('''function vueEditeur(id){
  const f = id ? FICHE[id] : null;''', '''function vueEditeur(id){
  if(!peut("redacteur")) return vueAccueil();
  const f = id ? FICHE[id] : null;''')

# ---------------------------------------------------------------- journal d'activité (administrateurs)
rep('/* ---------- connexion ---------- */', r'''/* ---------- journal d'activité ---------- */
const ACTIONS = {connexion: "Connexion", deconnexion: "Déconnexion", connexion_echec: "Échec de connexion", connexion_bloquee: "Connexion bloquée (trop d'essais)",
  memo_creation: "Mémo créé", memo_modification: "Mémo modifié", memo_suppression: "Mémo supprimé"};
async function vueJournal(){
  if(!peut("admin")) return vueAccueil();
  $("#view").innerHTML = `<div class="pagehead"><div class="crumb"><a href="#/">Accueil</a></div><h1>Journal d'activité</h1><p>Les 300 derniers évènements. Le journal complet est dans le dossier des données (audit.log) et dans les journaux du service.</p></div><div class="empty">Chargement…</div>`;
  try {
    const r = await api("GET", "/api/journal");
    const alerte = a => /echec|bloquee|sans_groupe|indisponible|suppression/.test(a);
    $("#view").querySelector(".empty").outerHTML = `<div class="fiche"><table><thead><tr><th>Date</th><th>Action</th><th>Compte</th><th>Adresse</th><th>Détail</th></tr></thead><tbody>${
      r.lignes.map(l => `<tr${alerte(l.action) ? ' class="alerte"' : ""}><td>${new Date(l.t * 1000).toLocaleString("fr-FR")}</td><td>${esc(ACTIONS[l.action] || l.action)}</td><td>${esc(l.utilisateur)}</td><td>${esc(l.ip)}</td><td>${esc(l.memo ? (FICHE[l.memo]?.titre || l.memo) : (l.role ? (ROLES[l.role] || l.role) : (l.erreur || "")))}</td></tr>`).join("")
      || `<tr><td colspan="5">Aucun évènement.</td></tr>`}</tbody></table></div>`;
  } catch(e){ toast(e.message); }
}

/* ---------- connexion ---------- */''')
rep('.btn.danger:hover{', 'tr.alerte td{color:#ffb4a8}\n.btn.danger:hover{')
rep('''  else if(r === "mesmemos") vueMesMemos();''', '''  else if(r === "mesmemos") vueMesMemos();
  else if(r === "journal") vueJournal();''')

exec(Path(__file__).with_name("entreprise_utilisateurs.py").read_text(encoding="utf-8"))
exec(Path(__file__).with_name("entreprise_domaines.py").read_text(encoding="utf-8"))
exec(Path(__file__).with_name("entreprise_fonctions.py").read_text(encoding="utf-8"))

assert "Codexyon" not in s, [m.start() for m in re.finditer("Codexyon", s)][:5]
assert "__NOM_APPLI__" in s and "__INITIALE__" in s
dst.parent.mkdir(parents=True, exist_ok=True)
dst.write_text(s, encoding="utf-8")
print("page entreprise écrite :", dst)
