# Incident 1 : validation de la configuration Kea impossible
- Symptôme : `kea-dhcp4 -t` répond "Unable to open file".
- Vérifications : droits de /etc/kea (_kea, 750), journal du noyau (apparmor DENIED dac_override).
- Cause : root, confiné par AppArmor, ne peut pas entrer dans /etc/kea.
- Correction : test lancé avec `runuser -u _kea -- kea-dhcp4 -t <fichier>`.
- Validation : syntaxe acceptée, service actif, écoute sur enp0s8.
