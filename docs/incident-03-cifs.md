# Incident 3 : montage CIFS refuse
- Symptome : mount error(95) avec vers=3.0.
- Verification : server min protocol dans smb.conf.
- Cause : SMB3 imposait une version plus recente que 3.0.
- Correction : server min protocol = SMB3_00.
- Validation : montage reussi, visible avec findmnt.
