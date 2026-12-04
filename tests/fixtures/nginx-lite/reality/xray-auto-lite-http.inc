server {
    listen 80;
    server_name reality.example.com;
    location ^~ /.well-known/acme-challenge/ {
        root /var/www/xray-auto-lite-acme;
        try_files $uri =404;
    }
    location ^~ /sub/ {
        access_log off;
        error_log /dev/null;
        return 404;
    }
    location / { return 301 https://$host$request_uri; }
}
server {
    listen 127.0.0.1:9443 ssl proxy_protocol;
    http2 on;
    set_real_ip_from 127.0.0.1;
    real_ip_header proxy_protocol;
    server_name reality.example.com;
    ssl_certificate /etc/letsencrypt/live/xray-auto-lite-931d91ec3dcd23ce7a000bdc66633562fac39dc3300d8a16f27e734da9830b68/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/xray-auto-lite-931d91ec3dcd23ce7a000bdc66633562fac39dc3300d8a16f27e734da9830b68/privkey.pem;
    root /var/www/xray-auto-lite/reality;
    index index.html;
    absolute_redirect off;
    access_log off;
    error_log /dev/null;
    error_page 404 /404.html;
    location ^~ /sub/ {
        alias /var/www/xray-auto-lite-subscriptions/;
        autoindex off;
        access_log off;
        error_log /dev/null;
        types {
            text/plain txt;
            application/json json;
            application/yaml yaml;
        }
        default_type application/octet-stream;
        add_header Cache-Control "no-store" always;
    }
    location / { try_files $uri $uri/ =404; }
}
