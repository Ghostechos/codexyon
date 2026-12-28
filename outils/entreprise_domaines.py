# Chargé par entreprise.py : panneau Domaines (créer, modifier, supprimer) et affichage des fiches d'exemple.
# (utilise les variables s et rep de entreprise.py)

# icône
rep('<symbol id="i-book"', '<symbol id="i-dossier" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M3 6.5A1.5 1.5 0 0 1 4.5 5H10l2 2.5h7.5A1.5 1.5 0 0 1 21 9v9.5a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 18.5z"/></symbol>\n  <symbol id="i-book"')

# fenêtre « Modifier le domaine »
rep('<header class="top">', """<div class="dlg" id="domDlg" role="dialog" aria-label="Modifier le domaine">
  <form id="domForm" autocomplete="off">
    <h2>Modifier le domaine</h2>
    <label class="field"><span>Nom</span><input id="dNom" required maxlength="60"></label>
    <label class="field"><span>Description</span><input id="dDesc" maxlength="160" placeholder="Ce qu'on range dans ce domaine"></label>
    <div class="field"><span>Couleur</span><div class="teintes" id="dTeintes"></div></div>
    <div class="err" id="domErr" role="alert"></div>
    <div class="actions"><button type="button" class="btn" id="domAnnuler">Annuler</button><button class="primary" id="domGo">Enregistrer</button></div>
  </form>
</div>
<header class="top">""")

rep('.nouvel .field{margin:0}', """.nouvel.dom4{grid-template-columns:1fr 1.4fr auto auto}
.teintes{display:flex;flex-wrap:wrap;gap:8px;align-items:center;min-height:46px}
.teintes button{width:30px;height:30px;border-radius:50%;border:2px solid transparent;background:var(--t);cursor:pointer;padding:0}
.teintes button[aria-pressed="true"]{border-color:var(--text);box-shadow:0 0 0 3px var(--bg)}
.teintes input[type=color]{width:34px;height:34px;border:1px solid var(--line2);border-radius:8px;background:var(--bg);padding:2px;cursor:pointer}
.pastille{display:inline-block;width:12px;height:12px;border-radius:50%;background:var(--c);margin-right:9px;vertical-align:-1px}
.utab td.d{white-space:normal;color:var(--muted);min-width:180px}
.nouvel .field{margin:0}""")
rep('@media (max-width:860px){.nouvel{grid-template-columns:1fr}}', '@media (max-width:860px){.nouvel,.nouvel.dom4{grid-template-columns:1fr}}')

# menu et route
rep("""    ${peut("admin") ? `<a class="nav${route === "utilisateurs" ? " on" : ""}" href="#/utilisateurs">""",
    """    ${peut("admin") ? `<a class="nav${route === "domaines" ? " on" : ""}" href="#/domaines"><svg><use href="#i-dossier"/></svg>Domaines</a>` : ""}
    ${peut("admin") ? `<a class="nav${route === "utilisateurs" ? " on" : ""}" href="#/utilisateurs">""")
rep("""  else if(r === "utilisateurs") vueUtilisateurs();""", """  else if(r === "utilisateurs") vueUtilisateurs();
  else if(r === "domaines") vueDomaines();""")

rep("/* ---------- connexion ---------- */", r"""/* ---------- panneau Domaines (administrateurs) ---------- */
function teintes(boite, couleurs, choisie, auChoix){
  const dessiner = c => {
    boite.innerHTML = couleurs.map(x => `<button type="button" style="--t:${x}" aria-label="Couleur ${x}" aria-pressed="${x === c}" data-t="${x}"></button>`).join("")
      + `<input type="color" value="${c}" aria-label="Autre couleur" title="Autre couleur">`;
    boite.querySelectorAll("[data-t]").forEach(b => b.onclick = () => { auChoix(b.dataset.t); dessiner(b.dataset.t); });
    boite.querySelector("input").oninput = e => { auChoix(e.target.value); boite.querySelectorAll("[data-t]").forEach(b => b.setAttribute("aria-pressed", "false")); };
  };
  dessiner(choisie); auChoix(choisie);
}
async function vueDomaines(){
  if(!peut("admin")) return vueAccueil();
  let R;
  try { R = await api("GET", "/api/domaines"); } catch(e){ return toast(e.message); }
  const pluriel = (n, mot) => `${n} ${mot}${n > 1 ? "s" : ""}`;
  $("#view").innerHTML = `<div class="pagehead"><div class="crumb"><a href="#/">Accueil</a></div><h1>Domaines</h1>
    <p>Les domaines rangent les mémos dans le menu. Ceux installés avec l'appli sont des exemples : renomme-les, change leur couleur ou supprime-les, comme les tiens.</p></div>
    <form class="nouvel dom4" id="domNouveau" autocomplete="off">
      <label class="field"><span>Nom du domaine</span><input id="nDom" required maxlength="60" placeholder="ex. Sauvegardes"></label>
      <label class="field"><span>Description</span><input id="nDesc" maxlength="160" placeholder="Ce qu'on range dans ce domaine"></label>
      <div class="field"><span>Couleur</span><div class="teintes" id="nTeintes"></div></div>
      <button class="primary" id="nDomGo">Créer le domaine</button>
    </form>
    <div class="fiche"><h2>Tous les domaines</h2><table class="utab"><thead><tr><th>Nom</th><th>Description</th><th>Contenu</th><th></th></tr></thead><tbody>${
      R.domaines.map(c => `<tr><td class="n"><span class="pastille" style="--c:${c.couleur}"></span><a href="#/cat/${esc(c.id)}">${esc(c.nom)}</a></td><td class="d">${esc(c.desc || "")}</td><td>${pluriel(c.memos, "mémo")}</td>
        <td class="a"><button class="mini" data-dom="edit" data-id="${esc(c.id)}">Modifier</button><button class="mini danger" data-dom="del" data-id="${esc(c.id)}">Supprimer</button></td></tr>`).join("")
      || `<tr><td colspan="4">Aucun domaine pour l'instant. Crée le premier avec le formulaire ci-dessus.</td></tr>`}</tbody></table></div>`;
  let couleurNouvelle = R.couleurs[R.domaines.length % R.couleurs.length];
  teintes($("#nTeintes"), R.couleurs, couleurNouvelle, c => couleurNouvelle = c);
  const apres = async msg => { toast(msg); await recharger(); router(); };
  $("#domNouveau").onsubmit = async e => {
    e.preventDefault(); $("#nDomGo").disabled = true;
    try { await api("POST", "/api/domaines", {nom: $("#nDom").value, desc: $("#nDesc").value, couleur: couleurNouvelle}); await apres("Domaine créé"); }
    catch(err){ toast(err.message); $("#nDomGo").disabled = false; }
  };
  document.querySelectorAll("[data-dom]").forEach(b => b.onclick = async () => {
    const c = R.domaines.find(x => x.id === b.dataset.id);
    try {
      if(b.dataset.dom === "edit") return ouvrirDomaine(c, R.couleurs);
      const question = c.memos
        ? `Supprimer le domaine « ${c.nom} » et ${c.memos === 1 ? "son mémo" : `ses ${c.memos} mémos`} ?\n\n${c.memos === 1 ? "Le mémo sera supprimé" : "Les mémos seront supprimés"} pour tout le monde. Pour les garder, déplace-les d'abord dans un autre domaine (bouton Modifier du mémo).`
        : `Supprimer le domaine « ${c.nom} » ?`;
      if(!confirm(question)) return;
      const r = await api("DELETE", "/api/domaines/" + encodeURIComponent(c.id) + (c.memos ? "?avec_memos=true" : ""));
      await apres(r.memos_supprimes ? `Domaine et ${pluriel(r.memos_supprimes, "mémo")} supprimés` : "Domaine supprimé");
    } catch(err){ toast(err.message); }
  });
}
let domEdite = null, domCouleur = "";
function ouvrirDomaine(c, couleurs){
  domEdite = c; $("#domErr").textContent = "";
  $("#dNom").value = c.nom; $("#dDesc").value = c.desc || "";
  teintes($("#dTeintes"), couleurs, c.couleur, x => domCouleur = x);
  $("#domDlg").classList.add("show"); setTimeout(() => $("#dNom").focus(), 50);
}
$("#domAnnuler").onclick = () => $("#domDlg").classList.remove("show");
$("#domForm").onsubmit = async e => {
  e.preventDefault(); $("#domGo").disabled = true;
  try {
    await api("PUT", "/api/domaines/" + encodeURIComponent(domEdite.id), {nom: $("#dNom").value, desc: $("#dDesc").value, couleur: domCouleur});
    $("#domDlg").classList.remove("show"); toast("Domaine modifié"); await recharger(); router();
  } catch(err){ $("#domErr").textContent = err.message; }
  finally { $("#domGo").disabled = false; }
};

/* ---------- connexion ---------- */""")

rep("""  memo_creation: "Mémo créé",""", """  domaine_creation: "Domaine créé", domaine_modification: "Domaine modifié", domaine_suppression: "Domaine supprimé",
  memo_creation: "Mémo créé",""")
rep("""(l.memo ? (FICHE[l.memo]?.titre || l.memo) : l.cible ?""", """(l.memo ? (FICHE[l.memo]?.titre || l.memo) : l.domaine ? l.domaine + (l.memos_supprimes ? " (avec " + l.memos_supprimes + " mémo" + (l.memos_supprimes > 1 ? "s" : "") + ")" : "") : l.cible ?""")

rep("""${f.perso ? '<span class="perso-tag">Mémo d’équipe</span>' : ""}""",
    """${f.perso ? `<span class="perso-tag">${f.demo ? "Exemple" : "Mémo d’équipe"}</span>` : ""}""")
rep("""${f.perso ? `<p class="auteur">Écrit par ${esc(f.auteur_nom || f.auteur || "?")}""",
    """${f.demo ? `<p class="auteur">Fiche d'exemple installée avec l'appli${peut("admin") ? " : modifie-la ou supprime-la librement" : ""}.</p>` : f.perso ? `<p class="auteur">Écrit par ${esc(f.auteur_nom || f.auteur || "?")}""")
rep("""<em>${r.f.perso ? "Mémo d'équipe" : esc(CAT[r.f.cat].nom)}</em>""", """<em>${r.f.perso && !r.f.demo ? "Mémo d'équipe" : esc(CAT[r.f.cat].nom)}</em>""")
rep("""Mémos de l'équipe<span class="n">${D.fiches.filter(f => f.perso).length || ""}</span>""", """Mémos de l'équipe<span class="n">${D.fiches.filter(f => f.perso && !f.demo).length || ""}</span>""")
rep("""  const perso = D.fiches.filter(f => f.perso).sort((a, b) => b.modifie - a.modifie).slice(0, 6);""",
    """  const perso = D.fiches.filter(f => f.perso && !f.demo).sort((a, b) => b.modifie - a.modifie).slice(0, 6);""")
rep("""  const liste = D.fiches.filter(f => f.perso).sort((a, b) => b.modifie - a.modifie);""",
    """  const liste = D.fiches.filter(f => f.perso && !f.demo).sort((a, b) => b.modifie - a.modifie);""")
