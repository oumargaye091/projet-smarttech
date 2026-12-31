#!/bin/bash
A=$(mktemp); echo test > /tmp/t.txt
trap 'rm -f "$A" /tmp/t.txt' EXIT
for u in dir01 dev01 compta01 admin01 support01; do
  read -rsp "Mot de passe $u : " p; echo >&2
  printf 'username=%s\npassword=%s\n' "$u" "$p" > "$A"
  for s in Direction Projets Comptabilite Administratif Commun; do
    smb() { smbclient "//fichiers.glsi.local/$s" -A "$A" -m SMB3 -c "$1" 2>&1; }
    out=$(smb "get lecture.txt /dev/null")
    if [[ $out == *ACCESS_DENIED* ]]; then r="REFUSE"
    elif [[ $out == *NT_STATUS* ]]; then r="ERREUR: $out"
    else
      out=$(smb "put /tmp/t.txt test_$u.txt")
      if [[ $out == *ACCESS_DENIED* ]]; then r="LECTURE SEULE"
      elif [[ $out == *NT_STATUS* ]]; then r="ERREUR: $out"
      else r="LECTURE + ECRITURE"; smb "rm test_$u.txt" >/dev/null; fi
    fi
    printf '%-10s %-14s %s\n' "$u" "$s" "$r"
  done
done
