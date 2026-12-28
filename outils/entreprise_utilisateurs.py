# Chargé par entreprise.py : panneau Utilisateurs, comptes locaux, changement de mot de passe.
# (utilise les variables s et rep de entreprise.py)

rep('<header class="top">', """<div class="dlg" id="mdpDlg" role="dialog" aria-label="Changer le mot de passe">
  <form id="mdpForm" autocomplete="off">
    <h2 id="mdpTitre">Changer mon mot de passe</h2>
    <p class="aide" id="mdpAide"></p>
    <label class="field"><span>Mot de passe actuel</span><input type="password" id="mdpAncien" required autocomplete="current-password"></label>
    <label class="field"><span>Nouveau mot de passe</span><input type="password" id="mdpNouveau" required autocomplete="new-password"><small>12 caractères minimum. Une phrase de passe est idéale.</small></label>
    <label class="field"><span>Confirmer</span><input type="password" id="mdpNouveau2" required autocomplete="new-password"></label>
    <div class="err" id="mdpErr" role="alert"></div>
    <div class="actions"><button type="button" class="btn" id="mdpAnnuler">Annuler</button><button class="primary" id="mdpGo">Changer le mot de passe</button></div>
  </form>
</div>
<div class="dlg" id="tmpDlg" role="dialog" aria-label="Mot de passe temporaire">
  <form id="tmpForm">
    <h2 id="tmpTitre">Compte créé</h2>
    <p class="aide">Transmets ce mot de passe à la personne par un canal sûr. Il ne sera <b>plus affiché</b>. Elle devra le changer à sa première connexion.</p>
    <div class="tmp"><span>Identifiant</span><code id="tmpLogin"></code><span>Mot de passe temporaire</span><code id="tmpMdp"></code></div>
    <p id="tmpAvert"></p>
    <div class="actions"><button type="button" class="btn" id="tmpCopier">Copier</button><button class="primary" id="tmpOk">J'ai noté le mot de passe</button></div>
  </form>
</div>
<header class="top">""")

rep('tr.alerte td{color:#ffb4a8}', """tr.alerte td{color:#ffb4a8}
.dlg .aide{color:var(--muted);font-size:14.5px;margin:-6px 0 16px}
.tmp{display:grid;grid-template-columns:auto 1fr;gap:8px 14px;align-items:center;background:var(--bg);border:1px solid var(--line2);border-radius:10px;padding:14px 16px;margin-bottom:6px}
.tmp span{color:var(--faint);font-size:13.5px}.tmp code{font:600 17px "IBM Plex Mono",monospace;user-select:all;overflow-wrap:anywhere}
.utab td,.utab th{white-space:nowrap}.utab td.n{white-space:normal}.utab td.a{white-space:normal;min-width:210px}
#tmpDlg form{width:min(500px,100%)}
#tmpAvert{color:var(--faint);font-size:13.5px}
.utab select{font:inherit;font-size:14px;background:var(--bg);color:var(--text);border:1px solid var(--line2);border-radius:8px;padding:5px 8px}
.utab .mini{height:32px;padding:0 10px;font-size:13.5px;border-radius:8px;border:1px solid var(--line2);background:var(--bg2);margin:2px}
.utab .mini:hover{border-color:var(--accent)}.utab .mini.danger:hover{border-color:#ff7a7a;color:#ff7a7a}
.etat{font-size:12.5px;font-weight:700;border-radius:99px;padding:2px 9px;background:var(--bg2);border:1px solid var(--line2)}
.etat.ok{color:#4fd1a5;border-color:#2c6e5a}.etat.off{color:#ff9b8f;border-color:#7a3b35}.etat.att{color:#ffd27a;border-color:#7a6430}
.nouvel{display:grid;grid-template-columns:1fr 1fr 180px auto;gap:12px;align-items:end;background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:16px 18px;margin:0 0 22px;max-width:1100px}
.nouvel .field{margin:0}.nouvel .primary{height:46px;padding:0 18px;width:auto}
@media (max-width:860px){.nouvel{grid-template-columns:1fr}}""")

# menu : Utilisateurs (admin) et Changer mon mot de passe (comptes locaux)
rep("""    ${peut("admin") ? `<a class="nav${route === "journal" ? " on" : ""}" href="#/journal">""",
    """    ${MOI?.source === "compte" ? `<button class="nav" type="button" onclick="document.body.classList.remove('menu');ouvrirMdp(false)"><svg><use href="#i-key"/></svg>Changer mon mot de passe</button>` : ""}
    ${peut("admin") ? `<a class="nav${route === "utilisateurs" ? " on" : ""}" href="#/utilisateurs"><svg><use href="#i-key"/></svg>Utilisateurs</a>` : ""}
    ${peut("admin") ? `<a class="nav${route === "journal" ? " on" : ""}" href="#/journal">""")
rep("""  else if(r === "journal") vueJournal();""", """  else if(r === "journal") vueJournal();
  else if(r === "utilisateurs") vueUtilisateurs();""")

# connexion : mot de passe temporaire → changement obligatoire avant d'entrer
rep("""        MOI = r.utilisateur; $("#loginPw").value = ""; $("#loginErr").textContent = ""; await ouvrir(); }""",
    """        MOI = r.utilisateur; $("#loginPw").value = ""; $("#loginErr").textContent = "";
        if(MOI.doit_changer) ouvrirMdp(true); else await ouvrir(); }""")
rep("""  if(s.connecte){ MOI = s.utilisateur; ouvrir(); }""",
    """  if(s.connecte){ const u = s.utilisateur; if(u.doit_changer){ verrouiller(); MOI = u; ouvrirMdp(true); } else { MOI = u; ouvrir(); } }""")
rep("""  if(r.status === 401 && url !== "/api/connexion"){ verrouiller(); throw new Error("Session expirée"); }""",
    """  if(r.status === 401 && url !== "/api/connexion" && url !== "/api/motdepasse"){ verrouiller(); throw new Error("Session expirée"); }
  if(r.status === 428){ ouvrirMdp(true); throw new Error(j.detail || "Mot de passe à changer"); }""")

rep("/* ---------- connexion ---------- */", r"""/* ---------- mot de passe (comptes locaux) ---------- */
let mdpObligatoire = false;
function ouvrirMdp(obligatoire){
  mdpObligatoire = obligatoire;
  $("#mdpForm").reset(); $("#mdpErr").textContent = "";
  $("#mdpTitre").textContent = obligatoire ? "Choisis ton mot de passe" : "Changer mon mot de passe";
  $("#mdpAide").textContent = obligatoire ? "Ton compte a un mot de passe temporaire. Choisis-en un nouveau pour continuer." : "";
  $("#mdpAncien").previousElementSibling.textContent = obligatoire ? "Mot de passe temporaire" : "Mot de passe actuel";
  $("#mdpAnnuler").textContent = obligatoire ? "Se déconnecter" : "Annuler";
  $("#mdpDlg").classList.add("show"); setTimeout(() => $("#mdpAncien").focus(), 50);
}
$("#mdpAnnuler").onclick = async () => {
  $("#mdpDlg").classList.remove("show");
  if(mdpObligatoire){ try { await api("POST", "/api/deconnexion"); } catch(e){} verrouiller(); }
};
$("#mdpForm").onsubmit = async e => {
  e.preventDefault();
  if($("#mdpNouveau").value !== $("#mdpNouveau2").value){ $("#mdpErr").textContent = "Les deux nouveaux mots de passe ne sont pas identiques."; return; }
  $("#mdpGo").disabled = true; $("#mdpErr").textContent = "Enregistrement…";
  try {
    await api("POST", "/api/motdepasse", {ancien: $("#mdpAncien").value, nouveau: $("#mdpNouveau").value});
    $("#mdpDlg").classList.remove("show"); $("#mdpForm").reset(); toast("Mot de passe changé");
    if(mdpObligatoire){ MOI.doit_changer = false; mdpObligatoire = false; await ouvrir(); }
  } catch(err){ $("#mdpErr").textContent = err.message; }
  finally { $("#mdpGo").disabled = false; }
};
function montrerTemporaire(titre, login, mdp, avert){
  $("#tmpTitre").textContent = titre; $("#tmpLogin").textContent = login; $("#tmpMdp").textContent = mdp;
  $("#tmpAvert").textContent = avert || ""; $("#tmpDlg").classList.add("show");
  $("#tmpCopier").onclick = async () => {
    const t = `Identifiant : ${login}\nMot de passe temporaire : ${mdp}\nAdresse : ${location.origin}`;
    let ok = false;
    try { if(navigator.clipboard && isSecureContext){ await navigator.clipboard.writeText(t); ok = true; } } catch(e){}
    if(!ok){ const x = document.createElement("textarea"); x.value = t; x.style.cssText = "position:fixed;opacity:0"; document.body.appendChild(x); x.select(); try { ok = document.execCommand("copy"); } catch(e){} x.remove(); }
    toast(ok ? "Copié" : "Sélectionne le texte pour le copier");
  };
}
$("#tmpOk").onclick = e => { e.preventDefault(); $("#tmpDlg").classList.remove("show"); $("#tmpMdp").textContent = ""; };

/* ---------- panneau Utilisateurs (administrateurs) ---------- */
const depuis = t => t ? new Date(t * 1000).toLocaleString("fr-FR", {dateStyle: "short", timeStyle: "short"}) : "jamais";
async function vueUtilisateurs(){
  if(!peut("admin")) return vueAccueil();
  let U;
  try { U = await api("GET", "/api/utilisateurs"); } catch(e){ return toast(e.message); }
  const selRole = (login, role) => `<select data-role="${esc(login)}" aria-label="Rôle de ${esc(login)}">${Object.entries(ROLES).map(([k, v]) => `<option value="${k}" ${k === role ? "selected" : ""}>${v}</option>`).join("")}</select>`;
  const etat = c => !c.actif ? '<span class="etat off">Désactivé</span>' : c.doit_changer ? '<span class="etat att">Mot de passe à choisir</span>' : '<span class="etat ok">Actif</span>';
  $("#view").innerHTML = `<div class="pagehead"><div class="crumb"><a href="#/">Accueil</a></div><h1>Utilisateurs</h1>
    <p>Crée les comptes des personnes qui utilisent ce site et choisis leur rôle. Chaque nouveau compte reçoit un mot de passe temporaire, à changer à la première connexion.</p></div>
    <form class="nouvel" id="nouvelForm" autocomplete="off">
      <label class="field"><span>Nom complet</span><input id="nNom" required maxlength="80" placeholder="Prénom Nom"></label>
      <label class="field"><span>Identifiant</span><input id="nLogin" required maxlength="64" placeholder="prenom.nom" autocapitalize="off" spellcheck="false"></label>
      <label class="field"><span>Rôle</span><select id="nRole">${Object.entries(ROLES).map(([k, v]) => `<option value="${k}">${v}</option>`).join("")}</select></label>
      <button class="primary" id="nGo">Créer le compte</button>
    </form>
    <div class="fiche"><h2>Comptes</h2><table class="utab"><thead><tr><th>Nom</th><th>Identifiant</th><th>Rôle</th><th>État</th><th>Dernière connexion</th><th></th></tr></thead><tbody>${
      U.comptes.map(c => `<tr><td class="n">${esc(c.nom)}</td><td><code>${esc(c.login)}</code></td><td>${selRole(c.login, c.role)}</td><td>${etat(c)}</td><td>${depuis(c.derniere_connexion)}</td>
        <td class="a"><button class="mini" data-act="${c.actif ? "off" : "on"}" data-l="${esc(c.login)}">${c.actif ? "Désactiver" : "Réactiver"}</button><button class="mini" data-act="reset" data-l="${esc(c.login)}">Nouveau mot de passe</button><button class="mini danger" data-act="del" data-l="${esc(c.login)}">Supprimer</button></td></tr>`).join("")
      || `<tr><td colspan="6">Aucun compte pour l'instant. Crée le premier avec le formulaire ci-dessus.</td></tr>`}</tbody></table></div>`;
  const recharger = () => vueUtilisateurs();
  $("#nouvelForm")?.addEventListener("submit", async e => {
    e.preventDefault(); $("#nGo").disabled = true;
    try {
      const r = await api("POST", "/api/utilisateurs", {nom: $("#nNom").value, login: $("#nLogin").value, role: $("#nRole").value});
      await recharger(); montrerTemporaire("Compte créé", r.login, r.mot_de_passe_temporaire);
    } catch(err){ toast(err.message); $("#nGo").disabled = false; }
  });
  $("#nNom")?.addEventListener("input", e => {        // identifiant proposé à partir du nom
    const l = $("#nLogin"); if(l.dataset.touche) return;
    l.value = norm(e.target.value).replace(/[^a-z0-9]+/g, ".").replace(/^\.|\.$/g, "");
  });
  $("#nLogin")?.addEventListener("input", e => e.target.dataset.touche = "1");
  document.querySelectorAll("[data-role]").forEach(sel => sel.onchange = async () => {
    try { await api("PUT", "/api/utilisateurs/" + encodeURIComponent(sel.dataset.role), {role: sel.value}); toast("Rôle changé"); }
    catch(err){ toast(err.message); recharger(); }
  });
  document.querySelectorAll("[data-act]").forEach(b => b.onclick = async () => {
    const l = b.dataset.l, a = b.dataset.act;
    try {
      if(a === "off"){ await api("PUT", "/api/utilisateurs/" + encodeURIComponent(l), {actif: false}); toast("Compte désactivé"); }
      else if(a === "on"){ await api("PUT", "/api/utilisateurs/" + encodeURIComponent(l), {actif: true}); toast("Compte réactivé"); }
      else if(a === "reset"){
        if(!confirm(`Créer un nouveau mot de passe temporaire pour « ${l} » ? L'ancien ne marchera plus.`)) return;
        const r = await api("POST", "/api/utilisateurs/" + encodeURIComponent(l) + "/reinitialiser");
        montrerTemporaire("Nouveau mot de passe", r.login, r.mot_de_passe_temporaire);
      }
      else if(a === "del"){
        if(!confirm(`Supprimer le compte « ${l} » ? Ses mémos restent.`)) return;
        await api("DELETE", "/api/utilisateurs/" + encodeURIComponent(l)); toast("Compte supprimé");
      }
      recharger();
    } catch(err){ toast(err.message); }
  });
}

/* ---------- connexion ---------- */""")

rep("""  memo_creation: "Mémo créé",""", """  utilisateur_creation: "Compte créé", utilisateur_modification: "Compte modifié", utilisateur_reinitialisation: "Mot de passe réinitialisé",
  utilisateur_suppression: "Compte supprimé", mot_de_passe_change: "Mot de passe changé",
  memo_creation: "Mémo créé",""")
rep("""(l.memo ? (FICHE[l.memo]?.titre || l.memo) : (l.role""",
    """(l.memo ? (FICHE[l.memo]?.titre || l.memo) : l.cible ? "→ " + l.cible + (l.role ? " (" + (ROLES[l.role] || l.role) + ")" : "") + (l.actif === false ? " (désactivé)" : l.actif === true ? " (réactivé)" : "") : (l.role""")
rep("""const alerte = a => /echec|bloquee|sans_groupe|indisponible|suppression/.test(a);""",
    """const alerte = a => /echec|bloquee|sans_groupe|indisponible|suppression|reinitialisation/.test(a);""")
