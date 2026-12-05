upstream lite_xhttp_socket { server unix:/run/xray-auto-lite-socket/xhttp.sock; }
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
    location / { try_files $uri $uri/ =404; }
}
server {
    listen 80;
    server_name xhttp.example.com;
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
    listen 127.0.0.1:7443 ssl proxy_protocol;
    http2 on;
    set_real_ip_from 127.0.0.1;
    real_ip_header proxy_protocol;
    server_name xhttp.example.com;
    ssl_certificate /etc/letsencrypt/live/xray-auto-lite-69eca2dd12ec8e28626f2a0442284b464754b38cf72316abff033e1fc1f51b46/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/xray-auto-lite-69eca2dd12ec8e28626f2a0442284b464754b38cf72316abff033e1fc1f51b46/privkey.pem;
    root /var/www/xray-auto-lite/xhttp;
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
    http2_body_preread_size 128k;
    client_body_buffer_size 2m;
    location ^~ /test-path/ {
        proxy_http_version 2;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_request_buffering off;
        proxy_buffering off;
        proxy_max_temp_file_size 0;
        client_max_body_size 0;
        proxy_read_timeout 1h;
        proxy_send_timeout 1h;
        proxy_pass http://lite_xhttp_socket;
    }
    location / { try_files $uri $uri/ =404; }
}
