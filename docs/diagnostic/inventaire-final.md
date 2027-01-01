# Inventaire final et schéma logique (31/12/2026)

## Machines

| Machine | Système | Interface | Adresse (/24) | Passerelle | DNS | Rôle |
|---|---|---|---|---|---|---|
| srv-glsi | Debian 13 | enp0s8 | 192.168.56.10 (statique) | aucune | | Kea, BIND9, SSH, VNC, noVNC, Samba |
| srv-glsi | Debian 13 | enp0s3 (pont) | 192.168.1.5 (peut changer) | 192.168.1.1 | 192.168.1.1 | Internet |
| Kali (hôte « 10 ») | Kali Linux | eth0 | 192.168.56.50 (DHCP réservé) | 192.168.56.1 | 192.168.56.10 | Client Linux |
| PC ODG | Windows 11 Pro | Ethernet 2 | 192.168.56.1 (DHCP réservé) | aucune | 192.168.56.10 pour .glsi.local | Client Windows |
| PC ODG | Windows 11 Pro | Wi-Fi | 192.168.1.3 | | | Internet |
| pc-direction | Windows 11 Enterprise (évaluation) | Ethernet | 192.168.56.20 (DHCP réservé) | aucune | 192.168.56.10 | Cible RDP |

## Schéma logique

```mermaid
flowchart TB
    subgraph LAB["Réseau du laboratoire 192.168.56.0/24, domaine glsi.local"]
        SRV["srv-glsi .10<br/>DHCP, DNS, SSH 22, SMB 445<br/>VNC 5902, noVNC 6080"]
        KALI["Kali .50<br/>client Linux"]
        WIN["PC ODG .1<br/>client Windows"]
        DIR["pc-direction .20<br/>RDP 3389"]
        KALI -->|"DHCP, DNS, SSH, VNC, SMB"| SRV
        WIN -->|"DHCP, DNS, SSH, noVNC, SMB"| SRV
        DIR -->|"DHCP, DNS"| SRV
        WIN -->|RDP| DIR
    end
    NET["Réseau domestique 192.168.1.0/24"]
    SRV -.->|enp0s3| NET
    WIN -.->|Wi-Fi| NET
```

## Évolution depuis l'inventaire initial

- Le domaine `glsi.lan` a été remplacé par `glsi.local`.
- Le serveur `worstation` a été renommé `srv-glsi`.
- La machine `pc-direction` a été ajoutée.
- Le PC Windows reçoit une réservation DHCP.
- Les ports 22, 80, 3389, 5902 et 6080 sont filtrés sur la carte en pont.

## Limite constatée

- srv-glsi ne résout pas `fichiers.glsi.local` avec son propre résolveur.
