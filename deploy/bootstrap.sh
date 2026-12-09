#!/usr/bin/env bash
# Prepara uma EC2 Ubuntu 24.04 do zero. Rode UMA vez, como usuário "ubuntu":
#   bash bootstrap.sh
set -euo pipefail

sudo apt-get update
sudo apt-get install -y docker.io docker-compose-v2 curl unattended-upgrades fail2ban
sudo snap install aws-cli --classic
sudo systemctl enable --now docker fail2ban
sudo usermod -aG docker "$USER"

# A t3.micro tem 1 GB de RAM: 1 GB de swap evita o kernel matar o Postgres em picos.
if [ ! -f /swapfile ]; then
  sudo fallocate -l 1G /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile
  sudo swapon /swapfile
  echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
fi

sudo mkdir -p /opt/sportagora
sudo chown "$USER":"$USER" /opt/sportagora

echo "Pronto. Saia e entre de novo no SSH (para o grupo docker valer)."
