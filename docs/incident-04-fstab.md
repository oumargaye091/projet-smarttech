# Incident 4 : le montage persistant échoue au démarrage
- Symptôme : aucun montage CIFS après redémarrage de Kali.
- Vérifications : grep sur fstab, mount -a, journalctl.
- Causes : mot de passe erroné dans le fichier d'identifiants (STATUS_LOGON_FAILURE) ; reste d'une ancienne ligne cassée dans fstab (ligne 20).
- Correction : fichier d'identifiants réécrit (droits 600), ligne cassée supprimée.
- Validation : après redémarrage, findmnt montre le partage et windows.txt est lisible.
