map_hash_bucket_size 272;
map $ssl_preread_server_name $lite_route {
    hostnames;
    xhttp.example.com lite_xhttp;
    include /etc/nginx/stream-sni.d/*.conf;
    default lite_xhttp;
}
upstream lite_xhttp { server 127.0.0.1:7443; }
include /etc/nginx/stream-upstreams.d/*.conf;
server {
    listen 443;
    proxy_protocol on;
    ssl_preread on;
    proxy_pass $lite_route;
}
