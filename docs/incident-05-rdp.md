# Incident 5 : connexion RDP refusee
- Symptome : identifiants de dir01 refuses.
- Verification : Get-LocalUser dans la VM.
- Cause : compte local dir01 absent.
- Correction : compte cree et ajoute aux utilisateurs RDP.
- Validation : session RDP par FQDN, whoami = dir01.
