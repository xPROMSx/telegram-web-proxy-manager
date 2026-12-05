map_hash_bucket_size 272;
map $ssl_preread_server_name $lite_route {
    hostnames;
    reality.example.com lite_reality;
    include /etc/nginx/stream-sni.d/*.conf;
    default lite_reality;
}
upstream lite_reality {
    server 127.0.0.1:8443 max_fails=0;
    server 127.0.0.1:9443 backup;
}
include /etc/nginx/stream-upstreams.d/*.conf;
server {
    listen 443;
    proxy_protocol on;
    ssl_preread on;
    proxy_pass $lite_route;
}
