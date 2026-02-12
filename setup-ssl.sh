#!/bin/bash
# First-time SSL setup script for karrigroup.com
# Run this AFTER pointing your domain's DNS to your server IP.

set -e

DOMAIN="karrigroup.com"
EMAIL="${1:?Usage: ./setup-ssl.sh your-email@example.com}"

echo "==> Step 1: Starting services with HTTP-only config..."
cp nginx/initial.conf nginx/default.conf
docker compose up -d chatbot nginx

echo "==> Step 2: Obtaining SSL certificate from Let's Encrypt..."
docker compose run --rm certbot certonly \
    --webroot \
    -w /var/www/certbot \
    -d "$DOMAIN" \
    -d "www.$DOMAIN" \
    --email "$EMAIL" \
    --agree-tos \
    --no-eff-email

echo "==> Step 3: Switching to HTTPS config..."
cat > nginx/default.conf << 'NGINX'
server {
    listen 80;
    server_name karrigroup.com www.karrigroup.com;

    location /.well-known/acme-challenge/ {
        root /var/www/certbot;
    }

    location / {
        return 301 https://$host$request_uri;
    }
}

server {
    listen 443 ssl;
    server_name karrigroup.com www.karrigroup.com;

    ssl_certificate     /etc/letsencrypt/live/karrigroup.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/karrigroup.com/privkey.pem;

    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    client_max_body_size 10M;

    location / {
        proxy_pass http://chatbot:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
NGINX

echo "==> Step 4: Reloading nginx with HTTPS..."
docker compose restart nginx

echo ""
echo "Done! Your chatbot is live at:"
echo "  https://karrigroup.com"
echo "  https://www.karrigroup.com"
