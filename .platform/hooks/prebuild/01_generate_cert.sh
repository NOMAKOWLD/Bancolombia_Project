#!/usr/bin/env bash
set -e

# install openssl
yum install -y openssl

# make nginx’s cert dir
mkdir -p /etc/pki/nginx

# generate into the exact place nginx expects
openssl req -x509 -newkey rsa:2048 -days 365 \
  -nodes \
  -keyout  /etc/pki/nginx/server.key \
  -out     /etc/pki/nginx/server.crt \
  -subj    "/CN=$(hostname -f)"

# tighten perms on the private key
chmod 600 /etc/pki/nginx/server.key