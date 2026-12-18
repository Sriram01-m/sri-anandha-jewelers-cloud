#!/usr/bin/env bash
# EC2 deployment script for Amazon Linux 2023 / Ubuntu 22.04+
# Assumes EC2 Instance Profile (SriAnandhaEC2AppRole) is attached for DynamoDB access.
set -euo pipefail

APP_DIR="/opt/sri-anandha-jewelers"
APP_USER="srianandha"

if ! id "$APP_USER" &>/dev/null; then
  sudo useradd --system --create-home --shell /sbin/nologin "$APP_USER"
fi

sudo mkdir -p "$APP_DIR"
sudo cp -r ./* "$APP_DIR"/
sudo chown -R "$APP_USER":"$APP_USER" "$APP_DIR"

python3 -m venv "$APP_DIR/.venv"
"$APP_DIR/.venv/bin/pip" install --upgrade pip
"$APP_DIR/.venv/bin/pip" install -r "$APP_DIR/requirements.txt" gunicorn

# Provision DynamoDB tables and initial bridal catalog using EC2 IAM Role credentials
"$APP_DIR/.venv/bin/python" "$APP_DIR/infra/create_tables.py"
"$APP_DIR/.venv/bin/python" "$APP_DIR/infra/seed_data.py"

# Install systemd service and hardened Nginx config
sudo cp "$APP_DIR/deploy/sri-anandha.service" /etc/systemd/system/sri-anandha.service
sudo cp "$APP_DIR/deploy/nginx.conf" /etc/nginx/conf.d/sri-anandha.conf

sudo systemctl daemon-reload
sudo systemctl enable --now sri-anandha
sudo nginx -t
sudo systemctl enable --now nginx
sudo systemctl restart nginx

echo "Deployment complete. Check health at http://localhost/health"
