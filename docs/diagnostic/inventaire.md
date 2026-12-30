# Inventaire initial (30/12/2026)

| Machine | Système | Interface | Adresse | DNS | Rôle |
|---|---|---|---|---|---|
| worstation | Debian 13 | enp0s8 | 192.168.56.10/24 (fixe) | 192.168.1.1 | Serveur |
| worstation | Debian 13 | enp0s3 (pont) | 192.168.1.5/24 | 192.168.1.1 | Internet |
| 10 | Kali Linux | eth0 | 192.168.56.50/24 (DHCP) | 192.168.56.10 | Client Linux |
| ODG | Windows 11 Pro | Ethernet 2 | 192.168.56.1/24 (fixe) | aucun | Client Windows |

## Écarts constatés
- Domaine glsi.lan au lieu de glsi.local.
- Noms des machines à harmoniser.
- SSH, RDP, VNC et noVNC écoutent sur toutes les cartes de srv.
- Kali : mDNS passe avant le DNS pour les noms en .local.
- Windows n'est pas encore client DHCP du laboratoire.
