"""Tests automatisés TP SMARTTECH, à lancer depuis cli-linux."""
import os
import subprocess
from pathlib import Path

import pytest
import yaml

RACINE = Path(__file__).resolve().parent.parent
SPEC = yaml.safe_load((RACINE / "spec" / "matrice-droits.yaml").read_text())

SRV_IP = "192.168.56.10"
CLI_IP = "192.168.56.50"
PONT_IP = "192.168.1.13"
FICHIERS = "fichiers.glsi.lan"
SRV = "srv.glsi.lan"
ADMIN = "oumar"


def lire_env():
    chemin = Path.home() / ".smarttech-tests.env"
    d = {}
    if chemin.exists():
        for ligne in chemin.read_text().splitlines():
            ligne = ligne.strip()
            if ligne and not ligne.startswith("#") and "=" in ligne:
                k, v = ligne.split("=", 1)
                d[k.strip()] = v.strip()
    return d


MOTS = lire_env()


def run(cmd, env=None, timeout=40):
    e = dict(os.environ)
    if env:
        e.update(env)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=timeout, env=e)
        return r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def mdp_de(user):
    if user not in MOTS:
        pytest.skip(f"pas de mot de passe pour {user} dans ~/.smarttech-tests.env")
    return MOTS[user]


def smb(partage, user, commande, mdp=None, proto="SMB3", extra=()):
    """smbclient ; le mot de passe passe par la variable PASSWD (jamais en argument)."""
    base = ["smbclient", f"//{FICHIERS}/{partage}", "-m", proto, *extra, "-c", commande]
    if mdp is None:
        return run(base + ["-N"])
    return run(base + ["-U", user], env={"PASSWD": mdp})


def reussi(rc, out):
    return rc == 0 and "NT_STATUS" not in out


def droits(user, partage):
    """Retourne (lecture, ecriture) attendues d'après le YAML."""
    groupes = set(SPEC["utilisateurs"][user]["groupes"])
    p = SPEC["partages"][partage]
    ecr = groupes & set(p.get("ecriture", []))
    lec = groupes & set(p.get("lecture", []))
    return bool(ecr or lec), bool(ecr)


UTILISATEURS = list(SPEC["utilisateurs"])
PARTAGES = [n for n, p in SPEC["partages"].items() if p.get("type") != "homes"]
COUPLES = [(u, p) for u in UTILISATEURS for p in PARTAGES]
HOMES = [(u, c) for u in UTILISATEURS for c in UTILISATEURS]


# ---------- DHCP ----------
def test_dhcp_adresse():
    rc, out = run(["ip", "-4", "-br", "addr"])
    assert CLI_IP in out, out


def test_dhcp_dns_et_domaine():
    texte = Path("/etc/resolv.conf").read_text()
    assert SRV_IP in texte
    assert "glsi.lan" in texte


# ---------- DNS ----------
@pytest.mark.parametrize("nom,attendu", [
    ("srv.glsi.lan", SRV_IP),
    ("fichiers.glsi.lan", SRV_IP),
    ("bureau.glsi.lan", SRV_IP),
    ("pc-win.glsi.lan", "192.168.56.1"),
    ("cli-linux.glsi.lan", CLI_IP),
])
def test_dns_direct(nom, attendu):
    rc, out = run(["dig", "+short", f"@{SRV_IP}", nom])
    assert attendu in out.split(), out


def test_dns_inverse():
    rc, out = run(["dig", "+short", f"@{SRV_IP}", "-x", CLI_IP])
    assert "cli-linux.glsi.lan." in out, out


def test_dns_resolveur_systeme():
    rc, out = run(["dig", "+short", FICHIERS])
    assert SRV_IP in out.split(), out


# ---------- SSH ----------
def test_ssh_par_cle():
    rc, out = run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8",
                   f"{ADMIN}@{SRV}", "true"])
    assert rc == 0, out


def test_ssh_mot_de_passe_refuse():
    rc, out = run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8",
                   "-o", "PubkeyAuthentication=no",
                   "-o", "PreferredAuthentications=password,keyboard-interactive",
                   f"{ADMIN}@{SRV}", "true"])
    assert rc != 0
    assert "Permission denied" in out, out


# ---------- Ports ----------
@pytest.mark.parametrize("port", [22, 53, 445, 3389, 6080])
def test_port_ouvert_sur_lan(port):
    rc, out = run(["nc", "-z", "-w", "3", SRV_IP, str(port)])
    assert rc == 0, f"port {port} fermé"


@pytest.mark.parametrize("port", [53, 139, 445])
def test_port_ferme_sur_pont(port):
    rc, out = run(["nc", "-z", "-w", "2", PONT_IP, str(port)])
    assert rc != 0, f"port {port} accessible sur la carte pont"


# ---------- Matrice des droits (générée depuis le YAML) ----------
@pytest.mark.parametrize("user,partage", COUPLES,
                         ids=[f"{u}-{p}" for u, p in COUPLES])
def test_droits(user, partage, tmp_path):
    mdp = mdp_de(user)
    lire, ecrire = droits(user, partage)

    rc, out = smb(partage, user, "ls", mdp)
    assert reussi(rc, out) == lire, f"lecture attendue={lire}\n{out}"
    if not lire:
        return

    local = tmp_path / "t.txt"
    local.write_text("test")
    nom = f"test-{user}-{os.getpid()}.txt"
    rc, out = smb(partage, user, f"put {local} {nom}", mdp)
    ecrit = reussi(rc, out) and "putting file" in out
    if ecrit:
        smb(partage, user, f"rm {nom}", mdp)
    assert ecrit == ecrire, f"écriture attendue={ecrire}\n{out}"


@pytest.mark.parametrize("user,cible", HOMES,
                         ids=[f"{u}-home-de-{c}" for u, c in HOMES])
def test_homes(user, cible):
    mdp = mdp_de(user)
    rc, out = smb(cible, user, "ls", mdp)
    assert reussi(rc, out) == (user == cible), out


# ---------- Accès invité ----------
@pytest.mark.parametrize("partage", PARTAGES)
def test_invite_refuse(partage):
    rc, out = smb(partage, None, "ls")
    assert not reussi(rc, out), out


# ---------- Protocole et chiffrement ----------
def test_smb2_refuse():
    """server min protocol = SMB3 : un client limité à SMB2 doit échouer."""
    mdp = mdp_de("dg")
    rc, out = smb("projets", "dg", "ls", mdp, proto="SMB2")
    assert not reussi(rc, out), out


def test_chiffrement_direction():
    """Accès à direction avec chiffrement SMB3 exigé côté client."""
    mdp = mdp_de("dg")
    rc, out = smb("direction", "dg", "ls", mdp,
                  extra=("--client-protection=encrypt",))
    assert reussi(rc, out), out


# ---------- Montage permanent Windows ----------
def test_fstab_une_seule_ligne_direction():
    lignes = [l for l in Path("/etc/fstab").read_text().splitlines()
              if "Direction" in l and not l.lstrip().startswith("#")]
    assert len(lignes) == 1
    assert "cifs" in lignes[0] and "vers=3.1.1" in lignes[0] and "seal" in lignes[0]
    assert ";" not in lignes[0]


def test_montage_direction():
    rc, out = run(["ls", "/mnt/direction"], timeout=30)
    assert rc == 0, out
    assert "bienvenue_direction.txt" in out, out
