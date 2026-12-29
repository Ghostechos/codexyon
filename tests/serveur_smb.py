"""Petit serveur SMB2 de test (impacket), utilisé par les tests de la sauvegarde réseau.
   python serveur_smb.py PORT DOSSIER UTILISATEUR MOT_DE_PASSE"""
import inspect, sys
import impacket.smbserver as m
from impacket import ntlm
# impacket renvoie parfois une valeur CreateAction hors norme (5) que Windows et Samba n'envoient jamais :
# on la corrige ici, pour le test uniquement.
src = inspect.getsource(m).replace("respSMBCommand['CreateAction'] = createDisposition\n",
                                   "respSMBCommand['CreateAction'] = createDisposition if createDisposition <= 3 else 2\n")
exec(compile(src, m.__file__, "exec"), m.__dict__)
port, dossier, ident, mdp = int(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
s = m.SimpleSMBServer(listenAddress="127.0.0.1", listenPort=port)
s.addShare("SAUVEGARDES", dossier, "Partage de test")
s.setSMB2Support(True)
s.addCredential(ident, 0, "aad3b435b51404eeaad3b435b51404ee", ntlm.compute_nthash(mdp).hex())
s.setSMBChallenge("")
s.start()
