#!/usr/bin/env python3
"""Applique spec/matrice-droits.yaml : groupes, utilisateurs, comptes Samba,
dossiers, ACL et smb.conf. Relancable sans erreur ni doublon.
Option --clair : coupe le chiffrement exige sur les partages (preuve tcpdump)."""
import argparse, grp, os, pwd, secrets, string, subprocess, sys
import yaml

COFFRE = "/root/smarttech-secrets"
SMB_CONF = "/etc/samba/smb.conf"
DEFAUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "spec", "matrice-droits.yaml")

GLOBAL = """[global]
   workgroup = WORKGROUP
   server string = SMARTTECH srv
   server role = standalone server

   interfaces = 127.0.0.1 192.168.56.10/24
   bind interfaces only = yes
   hosts allow = 127.0.0.1 192.168.56.0/24
   hosts deny = ALL
   disable netbios = yes
   smb ports = 445

   server min protocol = SMB3
   server signing = mandatory
   client signing = mandatory
   map to guest = never
   restrict anonymous = 2
   null passwords = no
   passdb backend = tdbsam

   load printers = no
   printing = bsd
   printcap name = /dev/null
   disable spoolss = yes

   log file = /var/log/samba/log.%m
   max log size = 1000
"""

HOMES = """[homes]
   comment = Dossier personnel
   valid users = %S
   read only = no
   browseable = no
   guest ok = no
   create mask = 0600
   directory mask = 0700
"""


def run(cmd, entree=None):
    subprocess.run(cmd, check=True, text=True, input=entree,
                   stdout=subprocess.DEVNULL)


def info(symbole, message):
    print(f"  [{symbole}] {message}")


def groupes_systeme():
    return {g.gr_name for g in grp.getgrall()}


def appliquer_groupes(groupes):
    for g in groupes:
        if g in groupes_systeme():
            info("=", f"groupe {g}")
        else:
            run(["groupadd", g])
            info("+", f"groupe {g} cree")


def appliquer_utilisateur(nom, groupes):
    try:
        pwd.getpwnam(nom)
        info("=", f"utilisateur {nom}")
    except KeyError:
        run(["useradd", "-m", "-s", "/usr/sbin/nologin", nom])
        info("+", f"utilisateur {nom} cree")
    os.chmod(pwd.getpwnam(nom).pw_dir, 0o700)
    actuels = {g.gr_name for g in grp.getgrall() if nom in g.gr_mem}
    voulus = set(groupes)
    if actuels != voulus:
        run(["usermod", "-G", ",".join(sorted(voulus)), nom])
        info("~", f"groupes de {nom} : {sorted(voulus)}")


def comptes_samba():
    sortie = subprocess.run(["pdbedit", "-L"], check=True, text=True,
                            capture_output=True).stdout
    return {l.split(":")[0] for l in sortie.splitlines() if l.strip()}


def appliquer_samba(nom, existants):
    fichier = os.path.join(COFFRE, nom)
    if nom in existants and os.path.exists(fichier):
        info("=", f"compte Samba {nom}")
        return
    mdp = "".join(secrets.choice(string.ascii_letters + string.digits)
                  for _ in range(16))
    fd = os.open(fichier, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(mdp + "\n")
    run(["smbpasswd", "-a", "-s", nom], entree=f"{mdp}\n{mdp}\n")
    run(["smbpasswd", "-e", nom])
    info("+", f"compte Samba {nom} (mot de passe dans {fichier})")


def appliquer_dossier(nom, p):
    chemin = p["path"]
    ecr = p.get("ecriture") or []
    lec = p.get("lecture") or []
    os.makedirs(chemin, exist_ok=True)
    run(["chown", "root:" + (ecr[0] if ecr else "root"), chemin])
    run(["setfacl", "-R", "-b", chemin])
    run(["chmod", "2770", chemin])
    acces = [f"g:{g}:rwX" for g in ecr] + [f"g:{g}:rX" for g in lec] + ["o::---"]
    defaut = [f"g:{g}:rwx" for g in ecr] + [f"g:{g}:rx" for g in lec] + ["o::---"]
    run(["setfacl", "-R", "-m", ",".join(acces), chemin])
    run(["setfacl", "-d", "-m", ",".join(defaut), chemin])
    info("=", f"dossier {chemin} (ecriture {ecr}, lecture {lec})")


def section_partage(nom, p, clair):
    ecr = p.get("ecriture") or []
    lec = p.get("lecture") or []
    valides = " ".join("@" + g for g in dict.fromkeys(ecr + lec))
    lignes = [f"[{nom}]", f"   path = {p['path']}", f"   valid users = {valides}",
              "   guest ok = no", "   read only = yes"]
    if ecr:
        lignes.append("   write list = " + " ".join("@" + g for g in ecr))
    lignes += ["   create mask = 0660", "   directory mask = 2770"]
    if p.get("chiffrement") and not clair:
        lignes.append("   server smb encrypt = required")
    return "\n".join(lignes) + "\n"


def appliquer_smbconf(partages, clair):
    texte = GLOBAL
    for nom, p in partages.items():
        if p.get("type") == "homes":
            texte += "\n" + HOMES
        else:
            texte += "\n" + section_partage(nom, p, clair)
    actuel = open(SMB_CONF).read() if os.path.exists(SMB_CONF) else ""
    if actuel == texte:
        info("=", "smb.conf inchange")
        return False
    if os.path.exists(SMB_CONF) and not os.path.exists(SMB_CONF + ".origine"):
        run(["cp", SMB_CONF, SMB_CONF + ".origine"])
    tmp = SMB_CONF + ".tmp"
    with open(tmp, "w") as f:
        f.write(texte)
    test = subprocess.run(["testparm", "-s", "--suppress-prompt", tmp],
                          capture_output=True, text=True)
    if test.returncode != 0:
        os.remove(tmp)
        sys.exit("ERREUR : smb.conf genere invalide\n" + test.stderr)
    os.replace(tmp, SMB_CONF)
    info("~", "smb.conf mis a jour")
    return True


def valider(spec):
    declares = set(spec.get("groupes", []))
    for u, d in spec["utilisateurs"].items():
        for g in d.get("groupes", []):
            if g not in declares:
                sys.exit(f"ERREUR : groupe {g} (utilisateur {u}) non declare")
    for n, p in spec["partages"].items():
        for g in (p.get("ecriture") or []) + (p.get("lecture") or []):
            if g not in declares:
                sys.exit(f"ERREUR : groupe {g} (partage {n}) non declare")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("yaml", nargs="?", default=DEFAUT)
    ap.add_argument("--clair", action="store_true",
                    help="coupe le chiffrement exige (preuve tcpdump)")
    args = ap.parse_args()
    if os.geteuid() != 0:
        sys.exit("A lancer en root")
    spec = yaml.safe_load(open(args.yaml))
    valider(spec)

    os.makedirs(COFFRE, mode=0o700, exist_ok=True)
    os.chmod(COFFRE, 0o700)

    print("Groupes");      appliquer_groupes(spec["groupes"])
    print("Utilisateurs")
    for u, d in spec["utilisateurs"].items():
        appliquer_utilisateur(u, d.get("groupes", []))
    print("Comptes Samba")
    existants = comptes_samba()
    for u in spec["utilisateurs"]:
        appliquer_samba(u, existants)
    print("Dossiers")
    for n, p in spec["partages"].items():
        if p.get("type") != "homes":
            appliquer_dossier(n, p)
    print("Samba")
    change = appliquer_smbconf(spec["partages"], args.clair)
    run(["systemctl", "enable", "smbd"])
    run(["systemctl", "restart" if change else "start", "smbd"])
    print("OK")


if __name__ == "__main__":
    main()
