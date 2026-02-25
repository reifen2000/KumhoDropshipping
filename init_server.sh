#!/bin/bash
# server_init.sh - Prep Ubuntu 24.04 for Kumho Middleware
# Usage: curl -s https://raw.githubusercontent.com/.../server_init.sh | bash

set -e

echo "--- 1. Updating System ---"
export DEBIAN_FRONTEND=noninteractive
apt-get update && apt-get upgrade -y

echo "--- 2. Installing Basic Tools ---"
apt-get install -y curl git ufw jq

echo "--- 3. Setting Up Firewall ---"
ufw allow 22/tcp
ufw allow 80/tcp
ufw allow 443/tcp
echo "y" | ufw enable

echo "--- 4. Installing Docker ---"
if ! command -v docker &> /dev/null; then
    curl -fsSL https://get.docker.com -o get-docker.sh
    sh get-docker.sh
    rm get-docker.sh
fi

echo "--- 5. Installing Docker Compose ---"
DOCKER_CONFIG=${DOCKER_CONFIG:-$HOME/.docker}
mkdir -p $DOCKER_CONFIG/cli-plugins
curl -SL https://github.com/docker/compose/releases/latest/download/docker-compose-linux-x86_64 -o $DOCKER_CONFIG/cli-plugins/docker-compose
chmod +x $DOCKER_CONFIG/cli-plugins/docker-compose

echo "--- SETUP COMPLETE ---"
echo "Docker version: $(docker --version)"
echo "Docker Compose version: $(docker compose version)"
echo "--- You can now deploy your code ---"
