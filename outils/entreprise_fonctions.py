# Chargé par entreprise.py : images dans les mémos, historique, accès par domaine, export et import.
# (utilise les variables s et rep de entreprise.py)

# ---------------------------------------------------------------- fenêtre « Importer des fichiers .md »
rep('<header class="top">', """<div class="dlg" id="impDlg" role="dialog" aria-label="Importer des fichiers Markdown">
  <form id="impForm" autocomplete="off">
    <h2>Importer des fichiers Markdown</h2>
    <p class="aide">Chaque fichier <code>.md</code> devient un mémo. Son titre est la première ligne <code># Titre</code>, ou à défaut le nom du fichier.</p>
    <label class="field"><span>Domaine</span><select id="impCat"></select></label>
    <label class="field"><span>Fichiers</span><input type="file" id="impFichiers" accept=".md,.markdown,.txt,text/markdown,text/plain" multiple required><small>Jusqu'à 50 fichiers à la fois.</small></label>
    <div class="err" id="impErr" role="alert"></div>
    <div class="actions"><button type="button" class="btn" id="impAnnuler">Annuler</button><button class="primary" id="impGo">Importer</button></div>
  </form>
</div>
<header class="top">""")

rep('.nouvel .field{margin:0}', """.fiche img{max-width:100%;height:auto;border-radius:10px;border:1px solid var(--line2);display:block;margin:14px 0}
.tools .img{border-style:dashed}
#mMd.depot{border-color:var(--accent);box-shadow:0 0 0 4px color-mix(in srgb,var(--accent) 18%,transparent)}
.envoi{font-size:13.5px;color:var(--faint);margin-top:6px;min-height:18px}
.cadenas{width:13px;height:13px;margin-left:6px;opacity:.65;flex:none}
.acces{font-size:12.5px;font-weight:700;border-radius:99px;padding:2px 9px;border:1px solid var(--line2);white-space:nowrap}
.acces.r{color:#ffd27a;border-color:#7a6430}.acces.a{color:#ff9b8f;border-color:#7a3b35}
.version{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 18px;margin:0 0 12px}
.version header{display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between}
.version header b{font-size:15.5px}.version header small{color:var(--faint);font-size:13.5px;display:block}
.version .fiche{margin-top:14px;border-top:1px solid var(--line);padding-top:6px}
.version.actuelle{border-color:color-mix(in srgb,var(--accent) 45%,var(--line))}
.barre-outils{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 22px}
.nouvel .field{margin:0}""")
rep('.nouvel.dom4{grid-template-columns:1fr 1.4fr auto auto}',
    '.nouvel.dom4{grid-template-columns:1fr 1.4fr 230px}.nouvel.dom4 .couleurs{grid-column:span 2}.nouvel.dom4 .primary{justify-self:start}')

# ---------------------------------------------------------------- menu : cadenas sur les domaines restreints
rep("""<span class="lbl" title="${esc(c.nom)}">${esc(c.nom)}</span><span class="n">${nb(c.id)}</span>""",
    """<span class="lbl" title="${esc(c.nom)}">${esc(c.nom)}</span>${c.acces && c.acces !== "tous" ? `<svg class="cadenas" aria-label="accès restreint"><use href="#i-lock"/></svg>` : ""}<span class="n">${nb(c.id)}</span>""")

# ---------------------------------------------------------------- route Historique
rep("""  else if(r === "domaines") vueDomaines();""", """  else if(r === "domaines") vueDomaines();
  else if(r === "historique") vueHistorique(a);""")

# ---------------------------------------------------------------- panneau Domaines : accès + export
rep('''      <div class="field"><span>Couleur</span><div class="teintes" id="nTeintes"></div></div>
      <button class="primary" id="nDomGo">Créer le domaine</button>''',
    '''      <label class="field"><span>Visible par</span><select id="nAcces">${CHOIX_ACCES}</select></label>
      <div class="field couleurs"><span>Couleur</span><div class="teintes" id="nTeintes"></div></div>
      <button class="primary" id="nDomGo">Créer le domaine</button>''')
rep('''    <div class="fiche"><h2>Tous les domaines</h2><table class="utab"><thead><tr><th>Nom</th><th>Description</th><th>Contenu</th><th></th></tr></thead><tbody>${''',
    '''    <div class="barre-outils"><a class="btn" href="/api/export" download>Exporter tous les mémos (.zip)</a></div>
    <div class="fiche"><h2>Tous les domaines</h2><table class="utab"><thead><tr><th>Nom</th><th>Description</th><th>Visible par</th><th>Contenu</th><th></th></tr></thead><tbody>${''')
rep('''<td class="d">${esc(c.desc || "")}</td><td>${pluriel(c.memos, "mémo")}</td>''',
    '''<td class="d">${esc(c.desc || "")}</td><td>${badgeAcces(c.acces)}</td><td>${pluriel(c.memos, "mémo")}</td>''')
rep('''      || `<tr><td colspan="4">Aucun domaine pour l'instant.''', '''      || `<tr><td colspan="5">Aucun domaine pour l'instant.''')
rep('''{nom: $("#nDom").value, desc: $("#nDesc").value, couleur: couleurNouvelle}''', '''{nom: $("#nDom").value, desc: $("#nDesc").value, couleur: couleurNouvelle, acces: $("#nAcces").value}''')
rep('''    <label class="field"><span>Description</span><input id="dDesc" maxlength="160" placeholder="Ce qu'on range dans ce domaine"></label>''',
    '''    <label class="field"><span>Description</span><input id="dDesc" maxlength="160" placeholder="Ce qu'on range dans ce domaine"></label>
    <label class="field"><span>Visible par</span><select id="dAcces"></select></label>''')
rep('''  $("#dNom").value = c.nom; $("#dDesc").value = c.desc || "";''',
    '''  $("#dNom").value = c.nom; $("#dDesc").value = c.desc || ""; $("#dAcces").innerHTML = CHOIX_ACCES; $("#dAcces").value = c.acces || "tous";''')
rep('''{nom: $("#dNom").value, desc: $("#dDesc").value, couleur: domCouleur}''', '''{nom: $("#dNom").value, desc: $("#dDesc").value, couleur: domCouleur, acces: $("#dAcces").value}''')

# ---------------------------------------------------------------- journal
rep("""  memo_creation: "Mémo créé",""", """  memo_restauration: "Mémo restauré", memo_import: "Mémos importés", image_envoi: "Image ajoutée", export: "Export des mémos",
  sauvegarde: "Sauvegarde automatique", sauvegarde_echec: "Sauvegarde ratée",
  memo_creation: "Mémo créé",""")
rep("""(l.memo ? (FICHE[l.memo]?.titre || l.memo) : l.domaine ?""",
    """(l.memo ? (FICHE[l.memo]?.titre || l.memo) : l.action === "sauvegarde" ? (l.fichier || "") + (l.taille ? " (" + l.taille + ")" : "") : l.action === "memo_import" ? l.nombre + " fichier" + (l.nombre > 1 ? "s" : "") : l.domaine ?""")
rep("""const alerte = a => /echec|bloquee|sans_groupe|indisponible|suppression|reinitialisation/.test(a);""",
    """const alerte = a => /echec|bloquee|sans_groupe|indisponible|suppression|reinitialisation|restauration/.test(a);""")

rep("/* ---------- connexion ---------- */", r"""/* ---------- accès par domaine ---------- */
const NOMS_ACCES = {tous: "Tout le monde", redacteurs: "Rédacteurs et administrateurs", admins: "Administrateurs seulement"};
const CHOIX_ACCES = Object.entries(NOMS_ACCES).map(([k, v]) => `<option value="${k}">${v}</option>`).join("");
const badgeAcces = a => !a || a === "tous" ? "Tout le monde" : `<span class="acces ${a === "admins" ? "a" : "r"}">${a === "admins" ? "Admins" : "Rédacteurs et admins"}</span>`;

/* ---------- images dans les mémos ---------- */
async function envoyerImage(fichier){
  if(!/^image\/(png|jpeg|gif|webp)$/.test(fichier.type)) throw new Error("Format accepté : PNG, JPEG, GIF ou WebP");
  if(fichier.size > 5 * 1024 * 1024) throw new Error("Image trop lourde (5 Mo maximum)");
  const r = await fetch("/api/images", {method: "POST", credentials: "same-origin", headers: {"X-Codex": "1", "Content-Type": fichier.type}, body: fichier});
  const j = await r.json().catch(() => ({}));
  if(!r.ok) throw new Error(j.detail || "Envoi de l'image impossible");
  return j.url;
}
function insererTexte(zone, texte){
  const a = zone.selectionStart, b = zone.selectionEnd;
  zone.value = zone.value.slice(0, a) + texte + zone.value.slice(b);
  zone.selectionStart = zone.selectionEnd = a + texte.length; zone.focus();
}
async function ajouterImages(fichiers){
  const zone = $("#mMd"), etat = $("#mEnvoi"); let n = 0;
  for(const f of fichiers){
    if(!f.type.startsWith("image/")) continue;
    etat.textContent = "Envoi de l'image…";
    try {
      const url = await envoyerImage(f);
      const nom = (f.name && f.name !== "image.png" ? f.name.replace(/\.[a-z0-9]+$/i, "") : "capture").replace(/[\[\]]/g, "");
      insererTexte(zone, `\n![${nom}](${url})\n`); n++;
    } catch(e){ toast(e.message); }
  }
  etat.textContent = n ? (n > 1 ? `${n} images ajoutées` : "Image ajoutée") : "";
}
const vueEditeurBase = vueEditeur;
vueEditeur = function(id){
  vueEditeurBase(id);
  const zone = $("#mMd"); if(!zone) return;
  $("#zEcrire .tools").insertAdjacentHTML("beforeend", `<button type="button" class="img" id="mImage">+ Image</button><input type="file" id="mImageF" accept="image/png,image/jpeg,image/gif,image/webp" multiple hidden>`);
  zone.insertAdjacentHTML("afterend", `<div class="envoi" id="mEnvoi">Astuce : colle une capture d'écran (Ctrl + V) ou glisse une image ici.</div>`);
  $("#mImage").onclick = () => $("#mImageF").click();
  $("#mImageF").onchange = e => { ajouterImages([...e.target.files]); e.target.value = ""; };
  zone.addEventListener("paste", e => {
    const f = [...(e.clipboardData?.items || [])].filter(i => i.kind === "file" && i.type.startsWith("image/")).map(i => i.getAsFile());
    if(f.length){ e.preventDefault(); ajouterImages(f); }
  });
  zone.addEventListener("dragover", e => { if([...e.dataTransfer.types].includes("Files")){ e.preventDefault(); zone.classList.add("depot"); } });
  zone.addEventListener("dragleave", () => zone.classList.remove("depot"));
  zone.addEventListener("drop", e => { zone.classList.remove("depot"); if(e.dataTransfer.files.length){ e.preventDefault(); ajouterImages([...e.dataTransfer.files]); } });
};

/* ---------- page d'un mémo : télécharger en .md, historique ---------- */
function telecharger(nom, texte, type = "text/markdown"){
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([texte], {type: type + ";charset=utf-8"}));
  a.download = nom; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500);
}
const nomFichier = t => (t.replace(/[\\/:*?"<>|]+/g, "-").trim() || "memo").slice(0, 80);
const vueFicheBase = vueFiche;
vueFiche = function(id){
  vueFicheBase(id);
  const f = FICHE[id], zone = document.querySelector(".fiche-actions"); if(!f || !zone) return;
  zone.insertAdjacentHTML("beforeend", `<button class="btn" id="mdBtn">Télécharger (.md)</button>${f.perso && peut("redacteur") && f.versions ? `<a class="btn" href="#/historique/${encodeURIComponent(f.id)}">Historique (${f.versions})</a>` : ""}`);
  $("#mdBtn").onclick = () => telecharger(nomFichier(f.titre) + ".md",
    `# ${f.titre}\n\n${f.resume ? "> " + f.resume + "\n\n" : ""}${(f.md || "").trim()}\n${f.tags?.length ? "\n---\nMots-clés : " + f.tags.join(", ") + "\n" : ""}`);
};
async function vueHistorique(id){
  const f = FICHE[id]; if(!f || !peut("redacteur")) return vueAccueil();
  const c = CAT[f.cat]; let R;
  try { R = await api("GET", "/api/memos/" + encodeURIComponent(id) + "/historique"); } catch(e){ return toast(e.message); }
  const date = t => t ? new Date(t * 1000).toLocaleString("fr-FR", {dateStyle: "long", timeStyle: "short"}) : "";
  $("#view").innerHTML = `<div class="pagehead"><div class="crumb"><a href="#/">Accueil</a> / <a href="#/cat/${c.id}">${esc(c.nom)}</a> / <a href="#/fiche/${f.id}">${esc(f.titre)}</a></div>
    <h1>Historique</h1><p>Les 20 dernières versions de ce mémo. Restaurer une version ne perd rien : la version actuelle est gardée dans l'historique.</p></div>
    <div class="version actuelle"><header><div><b>Version actuelle</b><small>${esc(date(R.actuelle.modifie))}${R.actuelle.modifie_par ? " par " + esc(R.actuelle.modifie_par) : ""}</small></div><a class="btn" href="#/fiche/${f.id}">Voir le mémo</a></header></div>
    ${R.versions.map(v => `<div class="version"><header><div><b>${esc(v.titre)}</b><small>${esc(date(v.modifie))}${v.modifie_par ? " par " + esc(v.modifie_par) : ""}</small></div>
      <div><button class="btn" data-voir="${v.n}">Voir</button> <button class="btn" data-rest="${v.n}">Restaurer cette version</button></div></header>
      <div class="fiche" id="v${v.n}" hidden>${v.html}</div></div>`).join("")}`;
  document.querySelectorAll("[data-voir]").forEach(b => b.onclick = () => {
    const z = $("#v" + b.dataset.voir); z.hidden = !z.hidden; b.textContent = z.hidden ? "Voir" : "Masquer";
    if(!z.hidden && !z.dataset.ok){ decorerCode(z, c.couleur); z.dataset.ok = 1; }
  });
  document.querySelectorAll("[data-rest]").forEach(b => b.onclick = async () => {
    if(!confirm("Restaurer cette version ? La version actuelle restera dans l'historique.")) return;
    try { await api("POST", "/api/memos/" + encodeURIComponent(id) + "/restaurer", {version: +b.dataset.rest});
          await recharger(); toast("Version restaurée"); location.hash = "#/fiche/" + id; } catch(e){ toast(e.message); }
  });
}

/* ---------- Mémos de l'équipe : importer des fichiers .md ---------- */
const vueMesMemosBase = vueMesMemos;
vueMesMemos = function(){
  vueMesMemosBase();
  if(!peut("redacteur")) return;
  document.querySelector(".pagehead").insertAdjacentHTML("afterend", `<div class="barre-outils"><a class="btn" href="#/nouveau">+ Nouveau mémo</a><button class="btn" id="impBtn">Importer des fichiers .md</button></div>`);
  $("#impBtn").onclick = () => {
    $("#impForm").reset(); $("#impErr").textContent = "";
    $("#impCat").innerHTML = D.categories.map(c => `<option value="${esc(c.id)}">${esc(c.nom)}</option>`).join("");
    $("#impDlg").classList.add("show");
  };
};
$("#impAnnuler").onclick = () => $("#impDlg").classList.remove("show");
$("#impForm").onsubmit = async e => {
  e.preventDefault();
  const fichiers = [...$("#impFichiers").files];
  if(!fichiers.length || fichiers.length > 50){ $("#impErr").textContent = "Choisis entre 1 et 50 fichiers."; return; }
  $("#impGo").disabled = true; $("#impErr").textContent = "Import en cours…";
  try {
    const contenus = await Promise.all(fichiers.map(async f => ({nom: f.name, contenu: await f.text()})));
    const r = await api("POST", "/api/import", {cat: $("#impCat").value, fichiers: contenus});
    $("#impDlg").classList.remove("show"); await recharger(); router();
    toast(r.crees.length > 1 ? `${r.crees.length} mémos importés` : "Mémo importé");
  } catch(err){ $("#impErr").textContent = err.message; }
  finally { $("#impGo").disabled = false; }
};

/* ---------- connexion ---------- */""")

# ---------------------------------------------------------------- rôle « Tout » : seuls ses comptes gèrent les administrateurs
rep("""  const selRole = (login, role) => `<select data-role="${esc(login)}" aria-label="Rôle de ${esc(login)}">${Object.entries(ROLES).map(([k, v]) => `<option value="${k}" ${k === role ? "selected" : ""}>${v}</option>`).join("")}</select>`;""",
    """  const rolesPossibles = Object.entries(ROLES).filter(([k]) => peutGerer(k));
  const selRole = (login, role) => !peutGerer(role) || login === MOI.login ? `<span class="role-fixe">${esc(ROLES[role] || role)}</span>`
    : `<select data-role="${esc(login)}" aria-label="Rôle de ${esc(login)}">${rolesPossibles.map(([k, v]) => `<option value="${k}" ${k === role ? "selected" : ""}>${v}</option>`).join("")}</select>`;""")
rep("""<select id="nRole">${Object.entries(ROLES).map(([k, v]) => `<option value="${k}">${v}</option>`).join("")}</select>""",
    """<select id="nRole">${rolesPossibles.map(([k, v]) => `<option value="${k}">${v}</option>`).join("")}</select>""")
rep("""        <td class="a"><button class="mini" data-act="${c.actif ? "off" : "on"}" data-l="${esc(c.login)}">""",
    """        <td class="a">${!peutGerer(c.role) ? `<span class="protege">Géré par un compte « Tout »</span>` : `<button class="mini" data-act="${c.actif ? "off" : "on"}" data-l="${esc(c.login)}">""")
rep("""<button class="mini danger" data-act="del" data-l="${esc(c.login)}">Supprimer</button></td></tr>`).join("")""",
    """<button class="mini danger" data-act="del" data-l="${esc(c.login)}">Supprimer</button>`}</td></tr>`).join("")""")
rep("""    <p>Crée les comptes des personnes qui utilisent ce site et choisis leur rôle. Chaque nouveau compte reçoit un mot de passe temporaire, à changer à la première connexion.</p></div>""",
    """    <p>Crée les comptes des personnes qui utilisent ce site et choisis leur rôle. Chaque nouveau compte reçoit un mot de passe temporaire, à changer à la première connexion.${MOI.role === "tout" ? "" : " Les comptes Administrateur et Tout se gèrent avec un compte « Tout »."}</p></div>""")
rep('.cadenas{', '.role-fixe{font-size:14px;font-weight:600}.protege{font-size:13px;color:var(--faint)}\n.cadenas{')

# ---------------------------------------------------------------- Paramètres : un seul menu, des onglets
rep('<symbol id="i-book"', '<symbol id="i-reglages" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></symbol>\n  <symbol id="i-book"')
rep("""    ${peut("admin") ? `<a class="nav${route === "domaines" ? " on" : ""}" href="#/domaines"><svg><use href="#i-dossier"/></svg>Domaines</a>` : ""}
    ${peut("admin") ? `<a class="nav${route === "utilisateurs" ? " on" : ""}" href="#/utilisateurs"><svg><use href="#i-key"/></svg>Utilisateurs</a>` : ""}
    ${peut("admin") ? `<a class="nav${route === "journal" ? " on" : ""}" href="#/journal"><svg><use href="#i-note"/></svg>Journal d'activité</a>` : ""}""",
    """    ${peut("admin") ? `<a class="nav${/^(parametres|domaines|utilisateurs|journal)/.test(route) ? " on" : ""}" href="#/parametres"><svg><use href="#i-reglages"/></svg>Paramètres</a>` : ""}""")
rep("""  else if(r === "historique") vueHistorique(a);""", """  else if(r === "historique") vueHistorique(a);
  else if(r === "parametres") vueParametres(a);""")
rep('.cadenas{', """.onglets{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 26px;padding:5px;background:var(--panel);border:1px solid var(--line);border-radius:12px;width:max-content;max-width:100%}
.onglets a{padding:9px 16px;border-radius:8px;color:var(--muted);font-weight:600;font-size:15px;text-decoration:none;white-space:nowrap}
.onglets a:hover{color:var(--text)}.onglets a.on{background:var(--bg2);color:var(--text);box-shadow:inset 0 0 0 1px var(--line2)}
.reglages{display:grid;gap:18px;max-width:760px}
.reglages .bloc{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:20px 22px}
.reglages .bloc h2{margin:0 0 4px;font-size:19px}.reglages .bloc>p{margin:0 0 16px;color:var(--muted);font-size:14.5px}
.reglages .deux{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.reglages .coche{display:flex;gap:10px;align-items:flex-start;margin:8px 0;font-size:15px}.reglages .coche input{margin-top:4px;width:17px;height:17px;accent-color:var(--accent)}
.reglages .coche small{display:block;color:var(--faint);font-size:13.5px}
.reglages .boutons{display:flex;flex-wrap:wrap;gap:10px;margin-top:16px;align-items:center}.reglages .boutons .primary{width:auto;padding:0 22px}
.etat-sauv{display:flex;gap:12px;align-items:flex-start;padding:14px 16px;border-radius:12px;border:1px solid var(--line2);background:var(--bg)}
.etat-sauv b{display:block}.etat-sauv small{color:var(--faint)}
.etat-sauv.ok{border-color:#2c6e5a}.etat-sauv.ko{border-color:#7a3b35}
.apercu-nom{display:flex;align-items:center;gap:12px;margin-top:6px;font-weight:700;font-size:20px}
.apercu-nom i{display:grid;place-items:center;width:38px;height:38px;border-radius:10px;font-style:normal;color:#0d1117;font-size:19px}
@media (max-width:700px){.reglages .deux{grid-template-columns:1fr}}
.cadenas{""")

rep("/* ---------- connexion ---------- */", r"""/* ---------- Paramètres ---------- */
const ONGLETS = [["apparence", "Apparence", "tout"], ["utilisateurs", "Utilisateurs", "admin"], ["domaines", "Domaines", "admin"],
                 ["sauvegarde", "Sauvegarde", "tout"], ["journal", "Journal", "admin"]];
function ongletsParametres(actif){
  const zone = document.querySelector("#view .pagehead"); if(!zone || document.querySelector("#view .onglets")) return;
  zone.querySelector(".crumb").innerHTML = `<a href="#/">Accueil</a> / <a href="#/parametres">Paramètres</a>`;
  zone.insertAdjacentHTML("afterend", `<nav class="onglets" aria-label="Paramètres">${ONGLETS.filter(o => peut(o[2]))
    .map(([k, v]) => `<a href="#/parametres/${k}" class="${k === actif ? "on" : ""}">${v}</a>`).join("")}</nav>`);
}
const vueUtilisateursBase = vueUtilisateurs, vueDomainesBase = vueDomaines, vueJournalBase = vueJournal;
vueUtilisateurs = async function(){ await vueUtilisateursBase(); ongletsParametres("utilisateurs"); };
vueDomaines = async function(){ await vueDomainesBase(); ongletsParametres("domaines"); };
vueJournal = async function(){ await vueJournalBase(); ongletsParametres("journal"); };
function vueParametres(onglet){
  if(!peut("admin")) return vueAccueil();
  const o = ONGLETS.find(x => x[0] === onglet && peut(x[2])) || ONGLETS.find(x => peut(x[2]));
  if(o[0] !== onglet){ history.replaceState(null, "", "#/parametres/" + o[0]); }
  ({apparence: vueApparence, utilisateurs: vueUtilisateurs, domaines: vueDomaines, sauvegarde: vueSauvegarde, journal: vueJournal})[o[0]]();
}
async function vueApparence(){
  let R; try { R = await api("GET", "/api/parametres"); } catch(e){ return toast(e.message); }
  let couleur = R.apparence.couleur;
  $("#view").innerHTML = `<div class="pagehead"><div class="crumb"></div><h1>Apparence</h1><p>Le nom et la couleur de l'appli, pour tout le monde : onglet du navigateur, page de connexion, appli installée sur téléphone.</p></div>
    <form class="reglages" id="appForm" autocomplete="off"><div class="bloc">
      <label class="field"><span>Nom de l'application</span><input id="aNom" required minlength="2" maxlength="40" value="${esc(R.apparence.nom)}"><small>La première lettre sert de logo.</small></label>
      <div class="field"><span>Couleur du thème</span><div class="teintes" id="aTeintes"></div></div>
      <div class="field"><span>Aperçu</span><div class="apercu-nom"><i id="aLogo"></i><span id="aTexte"></span></div></div>
      <div class="boutons"><button class="primary" id="aGo">Enregistrer</button></div></div></form>`;
  ongletsParametres("apparence");
  const maj = () => { const n = $("#aNom").value.trim() || "?"; $("#aLogo").textContent = n[0].toUpperCase(); $("#aLogo").style.background = couleur; $("#aTexte").textContent = n;
                      document.documentElement.style.setProperty("--accent", couleur); };
  teintes($("#aTeintes"), ["#7ea6ff", "#ff8800", "#4fd1a5", "#ff7a7a", "#c7b3ff", "#f5c542", "#38bdf8", "#f472b6"], couleur, c => { couleur = c; maj(); });
  $("#aNom").oninput = maj; maj();
  $("#appForm").onsubmit = async e => {
    e.preventDefault(); $("#aGo").disabled = true;
    try { await api("PUT", "/api/parametres/apparence", {nom: $("#aNom").value, couleur}); toast("Apparence enregistrée"); setTimeout(() => location.reload(), 600); }
    catch(err){ toast(err.message); $("#aGo").disabled = false; }
  };
}
async function vueSauvegarde(){
  let R; try { R = await api("GET", "/api/parametres"); } catch(e){ return toast(e.message); }
  const S = R.sauvegarde, d = S.dernier;
  const quand = t => new Date(t * 1000).toLocaleString("fr-FR", {dateStyle: "long", timeStyle: "short"});
  $("#view").innerHTML = `<div class="pagehead"><div class="crumb"></div><h1>Sauvegarde</h1>
    <p>Copie les domaines et les mémos sur un autre serveur : un partage Windows ou Samba (protocole SMB). Si l'entreprise a déjà un logiciel de sauvegarde, tu peux aussi le laisser sauvegarder le dossier des données du serveur.</p></div>
    <form class="reglages" id="sauvForm" autocomplete="off">
      ${d ? `<div class="etat-sauv ${d.ok ? "ok" : "ko"}"><span class="etat ${d.ok ? "ok" : "off"}">${d.ok ? "Réussie" : "Échec"}</span><div><b>Dernière sauvegarde : ${esc(quand(d.t))}</b>
        <small>${esc(d.message)}${d.ok && d.taille ? ` (${Math.max(1, Math.round(d.taille / 1024))} Ko)` : ""}</small></div></div>` : ""}
      <div class="bloc"><h2>Destination</h2><p>Le dossier est créé s'il n'existe pas. Utilise un compte dédié, qui n'a le droit d'écrire que dans ce dossier.</p>
        <label class="field"><span>Chemin réseau</span><input id="sChemin" value="${esc(S.chemin)}" placeholder="\\\\192.168.1.20\\Sauvegardes\\documentation" spellcheck="false" autocapitalize="off"><small>Adresse IP ou nom du serveur, nom du partage, puis le dossier. Exemple : <code>\\\\srv-fichiers\\Sauvegardes\\doc</code></small></label>
        <div class="deux"><label class="field"><span>Identifiant</span><input id="sUser" value="${esc(S.utilisateur)}" placeholder="svc-sauvegarde" autocapitalize="off" spellcheck="false" autocomplete="off"></label>
          <label class="field"><span>Domaine (facultatif)</span><input id="sDom" value="${esc(S.domaine)}" placeholder="ENTREPRISE" autocapitalize="off" spellcheck="false"></label></div>
        <label class="field"><span>Mot de passe</span><input type="password" id="sMdp" autocomplete="new-password" placeholder="${S.mdp_enregistre ? "Enregistré : laisse vide pour le garder" : ""}"><small>Chiffré sur le serveur, jamais réaffiché.</small></label>
        <div class="boutons"><button type="button" class="btn" id="sTest">Tester la connexion</button></div></div>
      <div class="bloc"><h2>Contenu et fréquence</h2><p>Une sauvegarde par jour, à l'heure choisie. Les plus anciennes sont supprimées du partage.</p>
        <label class="coche"><input type="checkbox" id="sLisible" ${S.lisible ? "checked" : ""}><span>Domaines et mémos lisibles<small>Un .zip : un dossier par domaine, un fichier Markdown par mémo, et les images. Lisible sans l'appli, par toute personne qui a accès au partage.</small></span></label>
        <label class="coche"><input type="checkbox" id="sComplete" ${S.complete ? "checked" : ""}><span>Sauvegarde complète chiffrée<small>Les données de l'appli telles quelles (mémos, images, comptes, journal), pour la restaurer à l'identique. Illisible sans la clé de chiffrement du serveur.</small></span></label>
        <div class="deux"><label class="field"><span>Heure</span><input type="time" id="sHeure" value="${esc(S.heure)}" required></label>
          <label class="field"><span>Jours à garder</span><input type="number" id="sJours" min="1" max="365" value="${S.jours}" required></label></div>
        <label class="coche"><input type="checkbox" id="sActif" ${S.actif ? "checked" : ""}><span><b>Activer la sauvegarde automatique</b></span></label>
        <div class="boutons"><button class="primary" id="sGo">Enregistrer</button><button type="button" class="btn" id="sMaintenant" ${S.chemin && S.mdp_enregistre ? "" : "disabled"}>Sauvegarder maintenant</button></div></div>
    </form>`;
  ongletsParametres("sauvegarde");
  const valeurs = () => ({chemin: $("#sChemin").value, utilisateur: $("#sUser").value, domaine: $("#sDom").value, mdp: $("#sMdp").value,
    heure: $("#sHeure").value, jours: +$("#sJours").value, lisible: $("#sLisible").checked, complete: $("#sComplete").checked, actif: $("#sActif").checked});
  $("#sTest").onclick = async () => {
    $("#sTest").disabled = true; $("#sTest").textContent = "Test en cours…";
    try { const r = await api("POST", "/api/parametres/sauvegarde/tester", valeurs()); toast((r.ok ? "✔ " : "✘ ") + r.message); }
    catch(err){ toast(err.message); } finally { $("#sTest").disabled = false; $("#sTest").textContent = "Tester la connexion"; }
  };
  $("#sauvForm").onsubmit = async e => {
    e.preventDefault(); $("#sGo").disabled = true;
    try { await api("PUT", "/api/parametres/sauvegarde", valeurs()); toast("Réglages de sauvegarde enregistrés"); vueSauvegarde(); }
    catch(err){ toast(err.message); $("#sGo").disabled = false; }
  };
  $("#sMaintenant").onclick = async () => {
    $("#sMaintenant").disabled = true; $("#sMaintenant").textContent = "Sauvegarde en cours…";
    try { const r = await api("POST", "/api/parametres/sauvegarde/lancer"); toast((r.ok ? "✔ Sauvegarde faite : " : "✘ ") + r.message); vueSauvegarde(); }
    catch(err){ toast(err.message); $("#sMaintenant").disabled = false; $("#sMaintenant").textContent = "Sauvegarder maintenant"; }
  };
}

/* ---------- connexion ---------- */""")
rep("""  sauvegarde: "Sauvegarde automatique", sauvegarde_echec: "Sauvegarde ratée",""",
    """  sauvegarde: "Sauvegarde automatique", sauvegarde_echec: "Sauvegarde ratée",
  sauvegarde_reseau: "Sauvegarde sur le partage", sauvegarde_reseau_echec: "Sauvegarde sur le partage ratée",
  parametres_apparence: "Apparence modifiée", parametres_sauvegarde: "Réglages de sauvegarde modifiés",""")
rep("""l.action === "sauvegarde" ? (l.fichier || "") + (l.taille ? " (" + l.taille + ")" : "")""",
    """/^sauvegarde/.test(l.action) ? (l.fichier || l.erreur || "") + (l.taille ? " (" + l.taille + ")" : "") : l.action === "parametres_apparence" ? (l.nom || "") : l.action === "parametres_sauvegarde" ? (l.chemin || "") + (l.actif ? " (activée)" : " (désactivée)")""")
