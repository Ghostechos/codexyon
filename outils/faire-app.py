#!/usr/bin/env python3
"""Transforme le portail (outils/portail.html) en page de l'application serveur (serveur/index.html) :
écran de connexion, données chargées après connexion, onglet Nouveau mémo, modifier / supprimer."""
from pathlib import Path

R = Path(__file__).resolve().parent.parent
s = (R / "outils" / "portail.html").read_text(encoding="utf-8")

def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:70], s.count(a))
    s = s.replace(a, b)

# ---------------------------------------------------------------- styles
rep('''  <a href="#/index" data-r="index"><svg><use href="#i-az"/></svg>Index</a>
  <a href="#/favoris" data-r="favoris"><svg><use href="#i-star"/></svg>Favoris</a>''', '''  <a href="#/nouveau" data-r="nouveau" class="plus"><svg><use href="#i-plus"/></svg>Nouveau</a>
  <a href="#/mesmemos" data-r="mesmemos"><svg><use href="#i-note"/></svg>Mes mémos</a>''')
rep('''<meta name="theme-color" content="#0d1117" media="(prefers-color-scheme: dark)">''', '''<link rel="manifest" href="/manifest.webmanifest">
<link rel="apple-touch-icon" href="/icones/apple-touch-icon.png">
<link rel="icon" type="image/png" href="/icones/icone-192.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Codexyon">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="theme-color" content="#0d1117" media="(prefers-color-scheme: dark)">''')
# polices servies par le NAS (pas d'appel à Google, marche hors ligne)
import re as _re
s = _re.sub(r'<link rel="preconnect"[^>]*>\n', "", s)
s = _re.sub(r'<link href="https://fonts.googleapis.com/[^"]+" rel="stylesheet">', """<style>
@font-face{font-family:"IBM Plex Sans";font-weight:400;font-display:swap;src:url(/fonts/ibm-plex-sans-latin-400-normal.woff2) format("woff2")}
@font-face{font-family:"IBM Plex Sans";font-weight:500;font-display:swap;src:url(/fonts/ibm-plex-sans-latin-500-normal.woff2) format("woff2")}
@font-face{font-family:"IBM Plex Sans";font-weight:600;font-display:swap;src:url(/fonts/ibm-plex-sans-latin-600-normal.woff2) format("woff2")}
@font-face{font-family:"IBM Plex Sans";font-weight:700;font-display:swap;src:url(/fonts/ibm-plex-sans-latin-700-normal.woff2) format("woff2")}
@font-face{font-family:"IBM Plex Mono";font-weight:400;font-display:swap;src:url(/fonts/ibm-plex-mono-latin-400-normal.woff2) format("woff2")}
@font-face{font-family:"IBM Plex Mono";font-weight:600;font-display:swap;src:url(/fonts/ibm-plex-mono-latin-600-normal.woff2) format("woff2")}
</style>""", s)
assert "fonts.googleapis" not in s
rep("@media (max-width:1180px)", """.compte{display:none}
@media (max-width:860px){.compte{display:block}#pwBtn,#lockBtn{display:none}
  .login{padding:max(16px,env(safe-area-inset-top)) 16px max(16px,env(safe-area-inset-bottom))}
  .login form{padding:28px 22px}
  .row2{grid-template-columns:1fr}
  .dlg{align-items:end;padding:0}.dlg form{width:100%;border-radius:16px 16px 0 0;padding-bottom:calc(24px + env(safe-area-inset-bottom))}}
/* connexion */
body.locked .top,body.locked .shell{display:none}
.login{display:none;min-height:100vh;place-items:center;padding:16px}
body.locked .login{display:grid}
.login form{width:min(400px,100%);background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:32px 28px;box-shadow:var(--shadow)}
.login svg{width:52px;height:52px;margin-bottom:14px}
.login h1{font:700 30px/1.1 "IBM Plex Sans",sans-serif;margin:0 0 6px}
.login p{color:var(--muted);margin:0 0 22px}
.field{display:block;margin-bottom:14px}
.field>span{display:block;font-size:14px;font-weight:700;margin-bottom:6px}
.field small{display:block;color:var(--faint);font-size:13px;margin-top:5px}
.field input,.field select,.field textarea{width:100%;border-radius:10px;border:1px solid var(--line2);background:var(--bg);color:var(--text);font:inherit;font-size:16px;padding:11px 13px}
.field textarea{font:14.5px/1.6 "IBM Plex Mono",monospace;min-height:380px;resize:vertical;tab-size:4}
.field input:focus,.field select:focus,.field textarea:focus{outline:none;border-color:var(--accent);box-shadow:0 0 0 4px color-mix(in srgb,var(--accent) 18%,transparent)}
.primary{height:46px;width:100%;border:0;border-radius:10px;background:var(--accent);color:var(--bg);font-weight:700;font-size:16px}
.primary:disabled{opacity:.6}
.err{color:#ff7a7a;min-height:22px;font-size:14px;margin-top:10px}
/* éditeur */
.editor{max-width:980px}
.row2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.tools{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 8px}
.tools button{height:34px;padding:0 11px;border-radius:8px;border:1px solid var(--line2);background:var(--bg2);font-size:13.5px}
.tools button:hover{border-color:var(--accent)}
.tabs{display:flex;gap:4px;margin-bottom:8px}
.tabs button{height:36px;padding:0 14px;border-radius:8px;border:1px solid transparent;background:none;color:var(--muted);font-weight:700}
.tabs button.on{background:var(--panel);border-color:var(--line2);color:var(--text)}
.preview{border:1px solid var(--line);border-radius:10px;padding:22px 24px;min-height:380px;background:var(--panel)}
.actions{display:flex;gap:10px;justify-content:flex-end;margin-top:18px}
.actions .primary{width:auto;padding:0 22px}
.btn.danger:hover{border-color:#ff7a7a;color:#ff7a7a}
.perso-tag{display:inline-block;font-size:12.5px;font-weight:700;color:var(--bg);background:var(--c);border-radius:99px;padding:1px 9px;margin-left:8px;vertical-align:middle}
.nav.new{color:var(--text);border:1px dashed var(--line2);margin-bottom:4px}
.nav.new:hover{border-color:var(--accent)}
.dlg{position:fixed;inset:0;z-index:50;display:none;place-items:center;padding:16px;background:rgba(5,10,20,.6)}
.dlg.show{display:grid}
.dlg form{width:min(420px,100%);background:var(--panel);border:1px solid var(--line2);border-radius:14px;padding:24px;box-shadow:var(--shadow)}
.dlg h2{font:700 21px "IBM Plex Sans",sans-serif;margin:0 0 16px}
@media (max-width:700px){.row2{grid-template-columns:1fr}}
@media (max-width:1180px)""")

# ---------------------------------------------------------------- écran de connexion + dialogue mot de passe
rep('<header class="top">', '''<div class="login">
  <form id="loginForm" autocomplete="off">
    <svg><use href="#logo"/></svg>
    <h1>Codexyon</h1>
    <p>Ta documentation est chiffrée. Entre ton mot de passe pour l'ouvrir.</p>
    <label class="field"><span>Mot de passe</span><input type="password" id="loginPw" required autocomplete="current-password"></label>
    <button class="primary" id="loginGo">Ouvrir</button>
    <div class="err" id="loginErr" role="alert"></div>
  </form>
</div>
<div class="dlg" id="pwDlg" role="dialog" aria-label="Changer le mot de passe">
  <form id="pwForm" autocomplete="off">
    <h2>Changer le mot de passe</h2>
    <label class="field"><span>Mot de passe actuel</span><input type="password" id="pwOld" required></label>
    <label class="field"><span>Nouveau mot de passe</span><input type="password" id="pwNew" required minlength="10"><small>10 caractères minimum. Garde-le dans ton gestionnaire de mots de passe : sans lui, rien n'est récupérable.</small></label>
    <label class="field"><span>Confirmer</span><input type="password" id="pwNew2" required></label>
    <div class="err" id="pwErr" role="alert"></div>
    <div class="actions"><button type="button" class="btn" id="pwCancel">Annuler</button><button class="primary" id="pwGo">Changer</button></div>
  </form>
</div>
<header class="top">''')
rep('<body>', '<body class="locked">')
rep('<div class="top-actions"><button class="ibtn" id="themeBtn"',
    '<div class="top-actions"><button class="ibtn" id="pwBtn" title="Changer le mot de passe" aria-label="Changer le mot de passe"><svg><use href="#i-key"/></svg></button><button class="ibtn" id="lockBtn" title="Se déconnecter" aria-label="Se déconnecter"><svg><use href="#i-lock"/></svg></button><button class="ibtn" id="themeBtn"')
rep('  <symbol id="logo"', '''  <symbol id="i-lock" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></symbol>
  <symbol id="i-key" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M17 6l3 3M15 8l2 2"/></symbol>
  <symbol id="i-plus" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></symbol>
  <symbol id="i-note" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5M9 13h7M9 17h5"/></symbol>
  <symbol id="logo"''')

# ---------------------------------------------------------------- données chargées après connexion
rep('''const D = /*__DONNEES__*/null;''', '''let D = {categories: [], fiches: [], glossaire: []};
async function api(m, url, corps){
  const r = await fetch(url, {method: m, headers: {"Content-Type": "application/json", "X-Mnemo": "1"}, credentials: "same-origin",
    body: corps ? JSON.stringify(corps) : undefined});
  let j = {}; try { j = await r.json(); } catch(e){}
  if(r.status === 401 && url !== "/api/connexion" && url !== "/api/motdepasse"){ verrouiller(); throw new Error("Session expirée"); }
  if(!r.ok) throw new Error(j.detail || ("Erreur " + r.status));
  return j;
}''')
rep('''const CAT = Object.fromEntries(D.categories.map(c => [c.id, c]));
const FICHE = Object.fromEntries(D.fiches.map(f => [f.id, f]));''', '''let CAT = {}, FICHE = {};''')
rep('''D.fiches.forEach(f => { f._n = norm(f.titre + " " + f.resume + " " + f.tags.join(" ")); f._p = norm(f.plein); });''',
'''function indexer(){
  CAT = Object.fromEntries(D.categories.map(c => [c.id, c]));
  FICHE = Object.fromEntries(D.fiches.map(f => [f.id, f]));
  D.fiches.forEach(f => { f._n = norm(f.titre + " " + f.resume + " " + f.tags.join(" ")); f._p = norm(f.plein); });
}
async function recharger(){ D = await api("GET", "/api/donnees"); indexer(); }''')

# ---------------------------------------------------------------- menu : nouveau mémo + mes mémos
rep('''    <div class="navgroup">
      <a class="nav${on("")}" href="#/">''', '''    <div class="navgroup">
      <a class="nav new${on("nouveau")}" href="#/nouveau"><svg><use href="#i-plus"/></svg>Nouveau mémo</a>
      <a class="nav${on("mesmemos")}" href="#/mesmemos"><svg><use href="#i-note"/></svg>Mes mémos<span class="n">${D.fiches.filter(f => f.perso).length || ""}</span></a>
      <a class="nav${on("")}" href="#/">''')

# ---------------------------------------------------------------- fiche : badge + modifier / supprimer
rep('''        <h1>${esc(f.titre)}</h1><p class="r">${esc(f.resume)}</p>''',
    '''        <h1>${esc(f.titre)}${f.perso ? '<span class="perso-tag">Mon mémo</span>' : ""}</h1>${f.resume ? `<p class="r">${esc(f.resume)}</p>` : ""}''')
rep('''          <button class="btn" onclick="print()"><svg><use href="#i-print"/></svg>Imprimer</button></div>''',
    '''          <button class="btn" onclick="print()"><svg><use href="#i-print"/></svg>Imprimer</button>
          ${f.perso ? `<a class="btn" href="#/modifier/${f.id}">Modifier</a><button class="btn danger" id="delBtn">Supprimer</button>` : ""}</div>''')
rep('''  decorerCode($("#corps"), c.couleur);''', '''  decorerCode($("#corps"), c.couleur);
  if(f.perso) $("#delBtn").onclick = async () => {
    if(!confirm(`Supprimer le mémo « ${f.titre} » ?`)) return;
    try { await api("DELETE", "/api/memos/" + encodeURIComponent(f.id)); FAV = FAV.filter(x => x !== f.id); store.set("favoris", FAV);
          await recharger(); toast("Mémo supprimé"); location.hash = "#/mesmemos"; } catch(e){ toast(e.message); }
  };''')

# ---------------------------------------------------------------- vues éditeur + mes mémos + connexion
rep('''/* ---------- navigation ---------- */''', r'''/* ---------- mes mémos ---------- */
function vueMesMemos(){
  const liste = D.fiches.filter(f => f.perso).sort((a, b) => b.modifie - a.modifie);
  $("#view").innerHTML = `<div class="pagehead"><div class="crumb"><a href="#/">Accueil</a></div><h1>Mes mémos</h1>
    <p>Tes fiches perso, chiffrées sur le NAS. Elles apparaissent aussi dans leur domaine, la recherche et l'index.</p></div>
    <div class="list">${liste.map(f => itemFiche(f, {extrait: "modifié le " + new Date(f.modifie * 1000).toLocaleDateString("fr-FR")})).join("")
      || `<div class="empty">Aucun mémo pour l'instant. <a href="#/nouveau">Crée le premier</a>.</div>`}</div>`;
}

const MODELE = `Une phrase pour dire à quoi sert ce mémo.

## Commandes

\`\`\`bash
# description de la commande
commande --option <valeur>
\`\`\`

## Bonnes pratiques

- Première règle à retenir.
- Deuxième règle.
`;
const BLOCS = [
  ["Bloc Bash", "\n```bash\n# description\ncommande\n```\n"],
  ["Bloc PowerShell", "\n```powershell\n# description\nGet-Commande\n```\n"],
  ["Bloc Cisco", "\n```\n! description\nshow running-config\n```\n"],
  ["Section Commandes", "\n## Commandes\n\n```bash\n\n```\n"],
  ["Section Bonnes pratiques", "\n## Bonnes pratiques\n\n- \n"],
  ["Tableau", "\n| Colonne | Colonne |\n|---|---|\n| valeur | valeur |\n"],
  ["Liste à cocher", "\n- [ ] étape 1\n- [ ] étape 2\n"],
];
function vueEditeur(id){
  const f = id ? FICHE[id] : null;
  if(id && !(f && f.perso)) return vueAccueil();
  const cats = D.categories;
  $("#view").innerHTML = `<div class="editor"><div class="pagehead"><div class="crumb"><a href="#/">Accueil</a> / <a href="#/mesmemos">Mes mémos</a></div>
      <h1>${f ? "Modifier le mémo" : "Nouveau mémo"}</h1><p>Écris en Markdown : les titres <code>##</code> deviennent des sections, les blocs de code ont un bouton Copier.</p></div>
    <form id="memoForm" autocomplete="off">
      <label class="field"><span>Titre</span><input id="mTitre" required maxlength="120" value="${esc(f?.titre || "")}" placeholder="Ex. Restaurer une VM Proxmox"></label>
      <div class="row2">
        <label class="field"><span>Domaine</span><select id="mCat">${cats.map(c => `<option value="${esc(c.id)}" ${f?.cat === c.id ? "selected" : ""}>${esc(c.nom)}</option>`).join("")}<option value="__nouveau">+ Nouveau domaine…</option></select></label>
        <label class="field" id="mNouvelleWrap" hidden><span>Nom du nouveau domaine</span><input id="mNouvelle" maxlength="60" placeholder="Ex. Mon infra"></label>
        <label class="field"><span>Mots-clés</span><input id="mTags" value="${esc((f?.tags || []).join(", "))}" placeholder="proxmox, sauvegarde, vm"><small>Séparés par des virgules : ils servent à la recherche.</small></label>
      </div>
      <label class="field"><span>Résumé</span><input id="mResume" maxlength="300" value="${esc(f?.resume || "")}" placeholder="Une ligne, affichée sous le titre et dans les listes"></label>
      <div class="field"><span>Contenu</span>
        <div class="tabs"><button type="button" class="on" id="tEcrire">Écrire</button><button type="button" id="tApercu">Aperçu</button></div>
        <div id="zEcrire"><div class="tools">${BLOCS.map((b, i) => `<button type="button" data-b="${i}">+ ${b[0]}</button>`).join("")}</div>
          <textarea id="mMd" spellcheck="false">${esc(f?.md ?? MODELE)}</textarea></div>
        <div id="zApercu" hidden><div class="preview fiche" id="mApercu"></div></div>
      </div>
      <div class="err" id="mErr" role="alert"></div>
      <div class="actions"><a class="btn" href="${f ? "#/fiche/" + f.id : "#/mesmemos"}">Annuler</a><button class="primary" id="mGo">${f ? "Enregistrer les modifications" : "Ajouter le mémo"}</button></div>
    </form></div>`;
  const ta = $("#mMd"), brouillon = "brouillon." + (id || "nouveau");
  if(!f){ const b = store.get(brouillon, null); if(b) ta.value = b; }
  ta.addEventListener("input", () => store.set(brouillon, ta.value));
  ta.addEventListener("keydown", e => { if(e.key === "Tab"){ e.preventDefault(); ta.setRangeText("    ", ta.selectionStart, ta.selectionEnd, "end"); } });
  document.querySelectorAll("[data-b]").forEach(b => b.onclick = () => { ta.focus(); ta.setRangeText(BLOCS[+b.dataset.b][1], ta.selectionStart, ta.selectionEnd, "end"); store.set(brouillon, ta.value); });
  $("#mCat").onchange = e => { $("#mNouvelleWrap").hidden = e.target.value !== "__nouveau"; if(!$("#mNouvelleWrap").hidden) $("#mNouvelle").focus(); };
  const onglet = ecrire => { $("#tEcrire").classList.toggle("on", ecrire); $("#tApercu").classList.toggle("on", !ecrire); $("#zEcrire").hidden = !ecrire; $("#zApercu").hidden = ecrire; };
  $("#tEcrire").onclick = () => onglet(true);
  $("#tApercu").onclick = async () => {
    onglet(false); $("#mApercu").textContent = "…";
    try { const r = await api("POST", "/api/apercu", {md: ta.value}); $("#mApercu").innerHTML = r.html; decorerCode($("#mApercu")); } catch(e){ $("#mApercu").textContent = e.message; }
  };
  $("#memoForm").onsubmit = async e => {
    e.preventDefault(); $("#mGo").disabled = true; $("#mErr").textContent = "";
    const nouv = $("#mCat").value === "__nouveau";
    const corps = {titre: $("#mTitre").value, cat: nouv ? "" : $("#mCat").value, nouvelle_cat: nouv ? $("#mNouvelle").value : "",
                   tags: $("#mTags").value, resume: $("#mResume").value, md: ta.value};
    try {
      const r = f ? await api("PUT", "/api/memos/" + encodeURIComponent(f.id), corps) : await api("POST", "/api/memos", corps);
      try { localStorage.removeItem("mnemo." + brouillon); } catch(x){}
      await recharger(); toast(f ? "Mémo enregistré" : "Mémo ajouté"); location.hash = "#/fiche/" + r.id;
    } catch(err){ $("#mErr").textContent = err.message; }
    finally { $("#mGo").disabled = false; }
  };
  $("#mTitre").focus();
}

/* ---------- connexion ---------- */
function verrouiller(){
  D = {categories: [], fiches: [], glossaire: []}; indexer();
  $("#view").innerHTML = ""; $("#side").innerHTML = "";
  document.body.classList.add("locked");
  $("#loginPw").value = ""; setTimeout(() => $("#loginPw").focus(), 50);
}
async function ouvrir(){
  await recharger();
  document.body.classList.remove("locked");
  router();
}
$("#loginForm").onsubmit = async e => {
  e.preventDefault(); $("#loginGo").disabled = true; $("#loginErr").textContent = "Vérification…";
  try { await api("POST", "/api/connexion", {mdp: $("#loginPw").value}); $("#loginPw").value = ""; $("#loginErr").textContent = ""; await ouvrir(); }
  catch(err){ $("#loginErr").textContent = err.message; $("#loginPw").select(); }
  finally { $("#loginGo").disabled = false; }
};
// sur téléphone, mot de passe et déconnexion passent dans le menu
const sidebarBase = sidebar;
sidebar = function(route){ sidebarBase(route);
  $("#side").insertAdjacentHTML("beforeend", `<div class="navgroup compte"><div class="navtitle">Compte</div>
    <button class="nav" type="button" onclick="document.body.classList.remove('menu');$('#pwBtn').click()"><svg><use href="#i-key"/></svg>Changer le mot de passe</button>
    <button class="nav" type="button" onclick="$('#lockBtn').click()"><svg><use href="#i-lock"/></svg>Se déconnecter</button></div>`);
};
$("#lockBtn").onclick = async () => { try { await api("POST", "/api/deconnexion"); } catch(e){} verrouiller(); };
$("#pwBtn").onclick = () => { $("#pwForm").reset(); $("#pwErr").textContent = ""; $("#pwDlg").classList.add("show"); $("#pwOld").focus(); };
$("#pwCancel").onclick = () => $("#pwDlg").classList.remove("show");
$("#pwForm").onsubmit = async e => {
  e.preventDefault();
  if($("#pwNew").value !== $("#pwNew2").value){ $("#pwErr").textContent = "Les deux nouveaux mots de passe ne sont pas identiques."; return; }
  $("#pwGo").disabled = true; $("#pwErr").textContent = "Rechiffrement…";
  try { await api("POST", "/api/motdepasse", {ancien: $("#pwOld").value, nouveau: $("#pwNew").value});
        $("#pwDlg").classList.remove("show"); $("#pwForm").reset(); toast("Mot de passe changé, tout a été rechiffré"); }
  catch(err){ $("#pwErr").textContent = err.message; }
  finally { $("#pwGo").disabled = false; }
};

/* ---------- navigation ---------- */''')

rep('''  if(r === "fiche") vueFiche(a);''', '''  if(document.body.classList.contains("locked")) return;
  if(r === "fiche") vueFiche(a);
  else if(r === "nouveau") vueEditeur();
  else if(r === "modifier") vueEditeur(a);
  else if(r === "mesmemos") vueMesMemos();''')
rep('''placeholder(); addEventListener("resize", placeholder);
router();''', '''placeholder(); addEventListener("resize", placeholder);
indexer();
api("GET", "/api/session").then(s => s.connecte ? ouvrir() : verrouiller()).catch(() => verrouiller());''')

(R / "build").mkdir(exist_ok=True); (R / "build" / "app.html").write_text(s, encoding="utf-8")
print("build/app.html écrit")
