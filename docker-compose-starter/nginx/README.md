# Nginx (docker compose)

Web server dan reverse proxy ringan untuk app lain di network `worknet` (n8n, 9router, hermes-agent).

| | |
|---|---|
| Image | `nginx:1.30.9-alpine3.24-slim` (rilis stable) |
| Limit | 0.5 CPU, 128 MB RAM, tanpa swap |
| Port | `80` di host → `80` di container (ganti lewat `NGINX_HTTP_PORT` di `.env`) |
| Network | `worknet` (external, dipakai bersama app lain) |
| Konfigurasi tambahan | `./data` → `/etc/nginx/conf.d` (read-only) |

Limit ditulis dengan `cpus`, `mem_limit`, dan `memswap_limit` di level service, bukan `deploy.resources`, jadi langsung berlaku di `docker compose up` biasa tanpa Docker Swarm.

## Struktur folder

```
nginx/
├── docker-compose.yml
├── .env.example          # opsional: port host dan TZ
├── README.md
└── data/                 # = /etc/nginx/conf.d di dalam container
    ├── 00-global.conf    # setting global: server_tokens, gzip, resolver Docker, map WebSocket
    ├── default.conf      # server default (halaman "Welcome to nginx!")
    └── healthz.conf      # endpoint healthcheck, jangan dihapus
```

## Menjalankan

### Pertama kali

```bash
cd nginx
cp .env.example .env              # opsional, kalau ingin ganti port / TZ
docker network create worknet     # kalau network belum ada
docker compose up -d
```

Cek hasilnya:

```bash
docker compose ps                 # STATUS harus "Up ... (healthy)" setelah ±10 detik
curl -I http://localhost          # HTTP/1.1 200 OK, header "Server: nginx" tanpa nomor versi
docker compose logs -f nginx      # access log dan error log (Ctrl+C untuk keluar)
```

Cek bahwa limit benar-benar berlaku:

```bash
docker inspect nginx --format '{{.HostConfig.NanoCpus}} {{.HostConfig.Memory}}'
# 500000000 134217728   -> 0.5 CPU, 128 MB

docker stats nginx --no-stream
# kolom MEM USAGE / LIMIT menunjukkan .../128MiB

docker compose exec nginx grep worker_processes /etc/nginx/nginx.conf
# worker_processes 1;   -> hasil autotune dari limit 0.5 CPU
```

### Perintah harian

| Tujuan | Perintah |
|---|---|
| Start, atau terapkan perubahan `docker-compose.yml` | `docker compose up -d` |
| Stop dan hapus container | `docker compose down` |
| Restart container | `docker compose restart nginx` |
| Cek sintaks config | `docker compose exec nginx nginx -t` |
| Terapkan config baru tanpa downtime | `docker compose exec nginx nginx -s reload` |
| Lihat seluruh config yang aktif (gabungan semua file) | `docker compose exec nginx nginx -T` |
| Log 100 baris terakhir lalu ikuti | `docker compose logs -f --tail 100 nginx` |

### Update versi image

Ganti tag `image:` di `docker-compose.yml` (mis. ke patch 1.30.x berikutnya), lalu:

```bash
docker compose pull
docker compose up -d
```

## Menambah konfigurasi

### Cara kerjanya

- Folder `./data` di-mount ke `/etc/nginx/conf.d`. File `/etc/nginx/nginx.conf` bawaan image berisi `include /etc/nginx/conf.d/*.conf;` di dalam blok `http { }`.
- Hanya file berakhiran `.conf` yang dibaca, berurutan sesuai abjad. Subfolder tidak ikut dibaca.
- Isi file berada di konteks `http`, jadi boleh berisi `server { }`, `upstream { }`, `map { }`, atau directive level http seperti `client_max_body_size`.
- Mount bersifat read-only: container tidak bisa mengubah file Anda. Edit file langsung dari host.
- Yang di-mount adalah folder, bukan file satu per satu, jadi file baru maupun file yang diedit langsung terlihat di container tanpa restart. Cukup reload.

### Langkah

1. Buat file baru di `./data`, mis. `./data/n8n.conf`. Sebaiknya satu domain atau satu app per file supaya mudah dikelola.
2. Cek sintaks:
   ```bash
   docker compose exec nginx nginx -t
   ```
3. Kalau keluar `syntax is ok` dan `test is successful`, terapkan:
   ```bash
   docker compose exec nginx nginx -s reload
   ```

Reload bersifat graceful: koneksi yang sedang berjalan tidak diputus. Kalau config salah, reload ditolak dan nginx tetap jalan dengan config lama. Sebaliknya, kalau container di-restart saat config salah, nginx tidak bisa start sama sekali, jadi selalu jalankan `nginx -t` dulu.

Untuk menonaktifkan config tanpa menghapusnya, ganti nama file jadi `.conf.disabled`, lalu reload.

### Contoh 1: reverse proxy ke app di network worknet

Container tujuan harus terhubung ke network `worknet` (n8n, 9router, dan hermes-agent di project ini sudah). Nginx memanggilnya dengan nama container.

`./data/n8n.conf`:

```nginx
server {
    listen 80;
    server_name n8n.domainanda.com;

    client_max_body_size 50m;            # upload file ke workflow

    location / {
        set $upstream http://n8n:5678;   # lewat variabel: nginx tetap bisa start walau n8n mati
        proxy_pass $upstream;

        proxy_http_version 1.1;
        proxy_set_header Upgrade           $http_upgrade;        # WebSocket (editor n8n)
        proxy_set_header Connection        $connection_upgrade;  # map-nya ada di 00-global.conf
        proxy_set_header Host              $host;
        proxy_set_header X-Real-IP         $remote_addr;
        proxy_set_header X-Forwarded-For   $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        proxy_buffering off;                 # respons streaming / SSE langsung diteruskan
        proxy_read_timeout 300s;
    }
}
```

Template yang sama bisa dipakai untuk app lain. Cukup ganti `server_name` dan `$upstream`:

| App | `$upstream` | Catatan |
|---|---|---|
| n8n | `http://n8n:5678` | Di `.env` n8n: set `N8N_PROXY_HOPS=1` dan `N8N_PUBLIC_URL` ke domain baru |
| 9router | `http://9router:20128` | Respons chat di-stream, `proxy_buffering off` wajib |
| hermes-agent | `http://hermes-agent:8642` | Sama, respons di-stream |

Kenapa memakai `set $upstream`? Kalau ditulis langsung `proxy_pass http://n8n:5678;`, nginx mencari IP `n8n` saat start. Kalau container n8n sedang mati, nginx gagal start dengan error `host not found in upstream`, dan semua situs lain ikut mati. Dengan variabel, nama container dicari saat ada request lewat `resolver 127.0.0.11` (DNS internal Docker, diset di `00-global.conf`). Kalau n8n mati, hanya domain itu yang mendapat 502.

Tes sebelum DNS domain diarahkan ke server:

```bash
curl -I -H "Host: n8n.domainanda.com" http://localhost
```

### Contoh 2: situs statis

1. Aktifkan baris volume html di `docker-compose.yml`:
   ```yaml
         - ./html:/usr/share/nginx/html:ro
   ```
2. Taruh file situs di `./html` (minimal `index.html`).
3. Karena ada volume baru, jalankan `docker compose up -d` (bukan sekadar reload) supaya container dibuat ulang.

`default.conf` sudah menyajikan `/usr/share/nginx/html`, jadi situs langsung tampil di `http://<host>/`. Untuk domain khusus, buat `./data/situs.conf`:

```nginx
server {
    listen 80;
    server_name www.domainanda.com;

    root /usr/share/nginx/html;
    index index.html;

    location / {
        try_files $uri $uri/ =404;
    }
}
```

### Contoh 3: HTTPS

1. Taruh sertifikat di `./certs`, mis. `fullchain.pem` dan `privkey.pem` (dari Let's Encrypt atau Cloudflare Origin Certificate), lalu `chmod 600 certs/privkey.pem`.
2. Di `docker-compose.yml`, aktifkan baris port `443` dan volume `./certs`, lalu `docker compose up -d`.
3. Ubah `./data/n8n.conf` jadi:

```nginx
server {
    listen 80;
    server_name n8n.domainanda.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    http2 on;
    server_name n8n.domainanda.com;

    ssl_certificate     /etc/nginx/certs/fullchain.pem;
    ssl_certificate_key /etc/nginx/certs/privkey.pem;
    ssl_protocols       TLSv1.2 TLSv1.3;
    ssl_session_cache   shared:SSL:1m;   # ±4000 sesi, hemat RAM
    ssl_session_timeout 1h;

    client_max_body_size 50m;

    location / {
        # isinya sama persis dengan blok location / di Contoh 1
    }
}
```

Setiap kali sertifikat diperbarui, jalankan `docker compose exec nginx nginx -s reload` supaya nginx memakai sertifikat baru.

## Aturan penting

- **Jangan menulis ulang directive yang sudah ada di `/etc/nginx/nginx.conf`**: `sendfile`, `keepalive_timeout`, `log_format main`, `default_type`, `include mime.types`, dan `worker_*`. Nginx akan gagal dengan error `"..." directive is duplicate`. Lihat isinya dengan `docker compose exec nginx cat /etc/nginx/nginx.conf`.
- **`healthz.conf` jangan dihapus**, dan port `8081` jangan dipakai di config lain. Healthcheck container memanggil `http://127.0.0.1:8081/healthz`.
- **Directive global cukup sekali.** `resolver`, `map $connection_upgrade`, `gzip`, dan `server_tokens` sudah ada di `00-global.conf`; jangan didefinisikan lagi di file lain.
- **Hemat RAM di limit 128 MB.** Konfigurasi biasa hanya memakai belasan MB. Yang bisa menghabiskan RAM: `proxy_buffers` atau `client_body_buffer_size` yang besar, `proxy_cache` dengan `keys_zone` besar, dan zone `limit_req`/`limit_conn` besar. Body upload yang besar ditulis ke file sementara, bukan ke RAM. Kalau container kehabisan memori, Docker me-restart-nya; cek dengan `docker inspect nginx --format '{{.State.OOMKilled}}'`.

## Troubleshooting

| Gejala | Penyebab dan solusi |
|---|---|
| Container restart terus | Ada config yang salah. `docker compose logs --tail 50 nginx` menunjukkan file dan nomor barisnya. Perbaiki, lalu `docker compose up -d`. |
| `host not found in upstream "..."` | `proxy_pass` ditulis langsung dengan nama container yang mati atau tidak ada di `worknet`. Pakai pola `set $upstream` seperti Contoh 1. |
| `502 Bad Gateway` | Container tujuan mati, tidak terhubung ke `worknet`, atau port salah. Tes dari dalam nginx: `docker compose exec nginx wget -qO- http://n8n:5678/healthz` |
| `"..." directive is duplicate` | Directive itu sudah ada di `nginx.conf` atau di file `.conf` lain. Hapus salah satunya. |
| `413 Request Entity Too Large` | Naikkan `client_max_body_size` di server block terkait. |
| Status `unhealthy` | `healthz.conf` terhapus atau diubah, atau ada config lain yang memakai port 8081. |
| Domain menampilkan "Welcome to nginx!" | `server_name` tidak cocok dengan domain yang diakses, sehingga request jatuh ke `default.conf`. Cek ejaan domain, lalu reload. |
| Port 80 di host sudah dipakai | Set `NGINX_HTTP_PORT=8080` (atau port lain) di `.env`, lalu `docker compose up -d`. |
| Log berisi `can not modify /etc/nginx/conf.d/default.conf (read-only file system?)` | Normal. Skrip bawaan image ingin menambahkan listen IPv6 ke `default.conf`, tapi folder di-mount read-only. Tidak perlu diapa-apakan. |
