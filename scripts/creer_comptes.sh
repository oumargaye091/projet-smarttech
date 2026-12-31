#!/bin/bash
set -e
umask 077
mkdir -p /root/smarttech-secrets

for g in direction developpeurs comptabilite administration support collaborateurs; do
  getent group $g >/dev/null || groupadd $g
done

for paire in dir:direction dev:developpeurs compta:comptabilite admin:administration support:support; do
  for n in 01 02; do
    u=${paire%:*}$n
    g=${paire#*:}
    id $u &>/dev/null || useradd -M -s /usr/sbin/nologin $u
    usermod -aG $g,collaborateurs $u
    if ! pdbedit -L | grep -q "^$u:"; then
      p=$(openssl rand -base64 12)
      printf '%s\n%s\n' "$p" "$p" | smbpasswd -s -a $u
      echo "$p" > /root/smarttech-secrets/$u
    fi
  done
done

mkdir -p /srv/partages
chmod 755 /srv/partages
for paire in Direction:direction Projets:developpeurs Comptabilite:comptabilite Administratif:administration Commun:collaborateurs; do
  d=/srv/partages/${paire%:*}
  mkdir -p $d
  chown root:${paire#*:} $d
  chmod 2770 $d
  setfacl -m d:g::rwx,d:o::--- $d
done
for d in Projets Administratif; do
  setfacl -m g:direction:rx,d:g:direction:rx /srv/partages/$d
done
