# Chargé par entreprise.py : panneau Domaines (créer, modifier, supprimer, masquer les domaines de démonstration).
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
.utab tr.masque td{opacity:.55}.utab tr.masque td.a{opacity:1}
.utab .mini[disabled]{opacity:.45;cursor:not-allowed}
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
    <p>Les domaines rangent les fiches et les mémos dans le menu. Crée ceux dont ton équipe a besoin, et masque les domaines de démonstration qui ne servent pas.</p></div>
    <form class="nouvel dom4" id="domNouveau" autocomplete="off">
      <label class="field"><span>Nom du domaine</span><input id="nDom" required maxlength="60" placeholder="ex. Sauvegardes"></label>
      <label class="field"><span>Description</span><input id="nDesc" maxlength="160" placeholder="Ce qu'on range dans ce domaine"></label>
      <div class="field"><span>Couleur</span><div class="teintes" id="nTeintes"></div></div>
      <button class="primary" id="nDomGo">Créer le domaine</button>
    </form>
    <div class="fiche"><h2>Domaines de l'équipe</h2><table class="utab"><thead><tr><th>Nom</th><th>Description</th><th>Contenu</th><th></th></tr></thead><tbody>${
      R.equipe.map(c => `<tr><td class="n"><span class="pastille" style="--c:${c.couleur}"></span><a href="#/cat/${esc(c.id)}">${esc(c.nom)}</a></td><td class="d">${esc(c.desc || "")}</td><td>${pluriel(c.memos, "mémo")}</td>
        <td class="a"><button class="mini" data-dom="edit" data-id="${esc(c.id)}">Modifier</button><button class="mini danger" data-dom="del" data-id="${esc(c.id)}" ${c.memos ? `disabled title="Déplace ou supprime d'abord ses mémos"` : ""}>Supprimer</button></td></tr>`).join("")
      || `<tr><td colspan="4">Aucun domaine pour l'instant. Crée le premier avec le formulaire ci-dessus.</td></tr>`}</tbody></table>
    <h2>Domaines de démonstration</h2><p>Fournis avec l'appli, avec quelques fiches d'exemple. Masquer un domaine le retire du menu, de la recherche et de l'accueil pour tout le monde ; on peut le réafficher à tout moment.</p>
    <table class="utab"><thead><tr><th>Nom</th><th>Description</th><th>Contenu</th><th>État</th><th></th></tr></thead><tbody>${
      R.demo.map(c => `<tr class="${c.masque ? "masque" : ""}"><td class="n"><span class="pastille" style="--c:${c.couleur}"></span>${c.masque ? esc(c.nom) : `<a href="#/cat/${esc(c.id)}">${esc(c.nom)}</a>`}</td><td class="d">${esc(c.desc || "")}</td>
        <td>${pluriel(c.fiches, "fiche")}${c.memos ? " · " + pluriel(c.memos, "mémo") : ""}</td><td>${c.masque ? '<span class="etat off">Masqué</span>' : '<span class="etat ok">Affiché</span>'}</td>
        <td class="a"><button class="mini" data-dom="${c.masque ? "afficher" : "masquer"}" data-id="${esc(c.id)}">${c.masque ? "Afficher" : "Masquer"}</button></td></tr>`).join("")}</tbody></table></div>`;
  let couleurNouvelle = R.couleurs[R.equipe.length % R.couleurs.length];
  teintes($("#nTeintes"), R.couleurs, couleurNouvelle, c => couleurNouvelle = c);
  const apres = async msg => { toast(msg); await recharger(); router(); };
  $("#domNouveau").onsubmit = async e => {
    e.preventDefault(); $("#nDomGo").disabled = true;
    try { await api("POST", "/api/domaines", {nom: $("#nDom").value, desc: $("#nDesc").value, couleur: couleurNouvelle}); await apres("Domaine créé"); }
    catch(err){ toast(err.message); $("#nDomGo").disabled = false; }
  };
  document.querySelectorAll("[data-dom]").forEach(b => b.onclick = async () => {
    const id = b.dataset.id, a = b.dataset.dom;
    const c = R.equipe.find(x => x.id === id) || R.demo.find(x => x.id === id);
    try {
      if(a === "edit") return ouvrirDomaine(c, R.couleurs);
      if(a === "del"){
        if(!confirm(`Supprimer le domaine « ${c.nom} » ?`)) return;
        await api("DELETE", "/api/domaines/" + encodeURIComponent(id)); await apres("Domaine supprimé");
      }
      if(a === "masquer"){
        if(!confirm(`Masquer « ${c.nom} » et ses fiches de démonstration pour tout le monde ?`)) return;
        await api("POST", "/api/domaines/" + encodeURIComponent(id) + "/masquer", {masque: true}); await apres("Domaine masqué");
      }
      if(a === "afficher"){ await api("POST", "/api/domaines/" + encodeURIComponent(id) + "/masquer", {masque: false}); await apres("Domaine affiché"); }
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
  domaine_masque: "Domaine masqué", domaine_affiche: "Domaine réaffiché",
  memo_creation: "Mémo créé",""")
rep("""(l.memo ? (FICHE[l.memo]?.titre || l.memo) : l.cible ?""", """(l.memo ? (FICHE[l.memo]?.titre || l.memo) : l.domaine ? l.domaine : l.cible ?""")
