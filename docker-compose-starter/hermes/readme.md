# Hermes Agent di Docker: compose, setup, custom model, dan Telegram

Dec 17, 2026 · @kevin truman

## Ringkasan dan prasyarat

Hermes Agent v1.0.6 dijalankan sebagai satu container `hermes-agent` dalam mode `gateway run`, dibatasi 1 CPU dan 1 GB RAM tanpa Docker Swarm. Semua data tersimpan di folder lokal `./data`, dan container bergabung ke network external `worknet` sehingga bisa memakai 9Router sebagai sumber model.

*Diagram: Satu container melayani Telegram dan API; semua state tersimpan di ./data (arsitektur hermes-agent · 1 container, 3 jenis sumber model)*

Telegram dihubungi dari dalam container (koneksi keluar), aplikasi lain memanggil API di port 8642, dan model dipanggil lewat `worknet`, host, atau internet sesuai provider yang dipilih.

**Prasyarat**

- Docker Engine dengan Docker Compose v2 (perintahnya `docker compose`, bukan `docker-compose`).
- Network `worknet` sudah ada (`docker network create worknet`).
- Server bisa mengakses internet keluar: Docker Hub, `api.telegram.org`, dan provider model.
- RAM bebas minimal 1 GB untuk container ini. Angka 1 CPU / 1 GB adalah spesifikasi minimum resmi; rekomendasi resminya 2 GB sampai 4 GB, dan tool browser (Playwright/Chromium) butuh minimal 2 GB.
- Akun Telegram, serta endpoint model beserta API key-nya (misalnya API key dari dashboard 9Router).

**Struktur folder**

```text
hermes-agent/
├── docker-compose.yml
├── .env.example
├── .env              # dibuat dari .env.example, khusus variabel compose
└── data/             # dibuat manual, lalu diisi oleh Hermes
    ├── config.yaml   # pengaturan non-rahasia: model, provider, Telegram
    ├── .env          # rahasia Hermes: API key model, token Telegram
    ├── SOUL.md       # identitas/persona agent
    └── sessions/  memories/  skills/  cron/  logs/
```

## File docker-compose.yml dan .env

Compose ini memakai image `nousresearch/hermes-agent:v1.0.6`, batas resource langsung (`cpus`, `mem_limit`) yang berlaku tanpa Swarm, dan bind mount `./data:/opt/data`. Simpan kedua file di bawah ini dalam satu folder.

**docker-compose.yml**

```yaml
# Hermes Agent (Nous Research): agent AI yang jalan terus sebagai gateway
# Telegram/Discord/dll. sekaligus API yang kompatibel dengan OpenAI.
#   API    : http://127.0.0.1:8642/v1        (dari host ini saja)
#            http://hermes-agent:8642/v1     (dari container lain di network worknet)
#   Health : http://127.0.0.1:8642/health
#
# Persiapan (sekali saja):
#   1. cp .env.example .env   lalu isi nilainya (perintah id/openssl ada di .env.example)
#   2. docker network create worknet   (kalau network belum ada)
#   3. mkdir -p ./data
#   4. docker compose run --rm hermes-agent setup   (wizard pertama kali, isi provider model)
#   5. docker compose up -d
#
# Dua file .env yang berbeda:
#   ./.env       -> variabel untuk docker compose (UID/GID, API_SERVER_KEY, TZ)
#   ./data/.env  -> rahasia milik Hermes (API key provider, token Telegram);
#                   diisi oleh `hermes setup`, `hermes model`, `hermes gateway setup`

name: hermes-agent

services:
  hermes-agent:
    image: nousresearch/hermes-agent:v1.0.6
    container_name: hermes-agent
    restart: unless-stopped
    command: ["gateway", "run"]

    # Batas resource tanpa swarm (langsung dipakai oleh `docker compose`)
    cpus: 1.0
    mem_limit: 1g
    memswap_limit: 1g          # sama dengan mem_limit = tidak boleh pakai swap
    # 1 CPU / 1 GB adalah spesifikasi MINIMUM resmi Hermes. Tool browser
    # (Playwright/Chromium) butuh minimal 2 GB: kalau mau dipakai, naikkan
    # mem_limit dan memswap_limit ke 2g, lalu aktifkan shm_size di bawah.
    # shm_size: "1g"

    # Jangan tambahkan `init: true` atau `user:` di service ini. Image memakai
    # s6-overlay sebagai PID 1: start sebagai root, lalu turun ke user `hermes`.
    # Pemilik file diatur lewat HERMES_UID / HERMES_GID.

    ports:
      - "127.0.0.1:8642:8642"   # API kompatibel OpenAI + health, hanya bisa diakses dari host ini
      # Hapus baris di atas kalau API cukup diakses dari container lain di worknet.
      # - "127.0.0.1:9119:9119" # dashboard web (aktifkan HERMES_DASHBOARD di bawah)
      # - "8443:8443"           # webhook Telegram, hanya kalau TELEGRAM_WEBHOOK_URL dipakai
      # Telegram mode default (long polling) TIDAK butuh port masuk apa pun.

    environment:
      # --- Pemilik file di ./data, samakan dengan user host (`id -u` / `id -g`) ---
      HERMES_UID: ${HERMES_UID:-10000}
      HERMES_GID: ${HERMES_GID:-10000}
      TZ: ${TZ:-Asia/Jakarta}

      # --- API server kompatibel OpenAI di port 8642 (juga dipakai healthcheck) ---
      API_SERVER_ENABLED: "true"
      API_SERVER_HOST: 0.0.0.0
      API_SERVER_PORT: "8642"
      API_SERVER_KEY: ${API_SERVER_KEY:?API_SERVER_KEY belum diisi di .env}
      # API_SERVER_CORS_ORIGINS: https://chat.domainanda.com   # kalau dipanggil dari browser

      # --- Dashboard web (opsional; menambah pemakaian RAM) ---
      # HERMES_DASHBOARD: "1"
      # HERMES_DASHBOARD_BASIC_AUTH_USERNAME: ${HERMES_DASHBOARD_USER}
      # HERMES_DASHBOARD_BASIC_AUTH_PASSWORD: ${HERMES_DASHBOARD_PASSWORD}
      # HERMES_DASHBOARD_BASIC_AUTH_SECRET: ${HERMES_DASHBOARD_SECRET}

      # API key provider model dan token Telegram sengaja TIDAK ditaruh di sini.
      # Simpan di ./data/.env. Variabel di blok ini MENIMPA nilai di ./data/.env,
      # jadi jangan definisikan variabel yang sama di dua tempat.

    volumes:
      - ./data:/opt/data         # config.yaml, .env, SOUL.md, sessions, memories, skills, cron, logs

    extra_hosts:
      - "host.docker.internal:host-gateway"   # untuk model lokal di host (Ollama, LM Studio, vLLM)

    networks:
      - worknet

    healthcheck:
      test: ["CMD", "python3", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8642/health', timeout=5)"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 60s

    stop_grace_period: 30s

    logging:
      driver: json-file
      options:
        max-size: "10m"
        max-file: "3"

networks:
  worknet:
    external: true
```

**.env.example** (salin jadi `.env`)

```bash
# Cara cepat generate semuanya sekaligus:
#   echo "HERMES_UID=$(id -u)"                     >  .env
#   echo "HERMES_GID=$(id -g)"                     >> .env
#   echo "API_SERVER_KEY=$(openssl rand -hex 32)"  >> .env
#   echo "TZ=Asia/Jakarta"                         >> .env
#   chmod 600 .env

HERMES_UID=
HERMES_GID=
API_SERVER_KEY=
TZ=Asia/Jakarta

# Opsional: login dashboard web
# HERMES_DASHBOARD_USER=admin
# HERMES_DASHBOARD_PASSWORD=
# HERMES_DASHBOARD_SECRET=
```

**Alasan setiap pengaturan**

| Bagian | Nilai | Alasan |
| --- | --- | --- |
| `image` | `v1.0.6` | Versi dikunci. Tag `latest` dan `stable` ikut berpindah setiap ada rilis baru. |
| `command` | `gateway run` | Mode service jangka panjang yang menjalankan Telegram dan API server. |
| `cpus`, `mem_limit`, `memswap_limit` | `1.0`, `1g`, `1g` | Batas resource yang dibaca langsung oleh `docker compose`, tanpa Swarm. Swap dimatikan. |
| `volumes` | `./data:/opt/data` | Seluruh state Hermes ada di sini; image-nya sendiri stateless. |
| `HERMES_UID`, `HERMES_GID` | dari `.env` | User `hermes` di container (bawaan UID 10000) di-remap agar file di `./data` milik user host dan bisa diedit tanpa sudo. |
| `API_SERVER_*` | aktif, `0.0.0.0:8642`, key wajib | API kompatibel OpenAI untuk aplikasi lain, sekaligus endpoint health. Compose menolak start kalau `API_SERVER_KEY` kosong. |
| `ports` | `127.0.0.1:8642` | API hanya terbuka untuk host sendiri; container lain memakai `http://hermes-agent:8642` lewat `worknet`. |
| `extra_hosts` | `host.docker.internal:host-gateway` | Di Linux nama ini tidak ada secara default; dibutuhkan untuk memanggil model lokal di host. |
| `networks` | `worknet` (external) | Satu network dengan 9Router dan reverse proxy. |
| `healthcheck` | `GET /health` tiap 30 detik | Status `healthy` terlihat di `docker compose ps`. |
| `logging` | json-file, 10 MB × 3 | Log Docker tidak memenuhi disk. |
| tanpa `init` / `user` | – | s6-overlay harus menjadi PID 1 dan start sebagai root sebelum turun ke user `hermes`. |

**Dua file .env yang berbeda.** `./.env` hanya dibaca `docker compose` untuk mengisi variabel di file compose. `./data/.env` adalah milik Hermes: berisi API key provider dan token Telegram, dan diisi oleh wizard `hermes setup`, `hermes model`, dan `hermes gateway setup`. Variabel di blok `environment` compose menimpa nilai di `./data/.env`, jadi jangan definisikan variabel yang sama di dua tempat.

## Setup pertama kali

Setup awal terdiri dari tujuh langkah; wizard `setup` cukup dijalankan sekali karena hasilnya tersimpan di `./data`. Semua perintah dijalankan di folder yang berisi `docker-compose.yml`.

1. **Siapkan folder dan file.**

   ```bash
   mkdir -p ~/docker/hermes-agent/data
   cd ~/docker/hermes-agent
   # salin docker-compose.yml dan .env.example ke folder ini
   ```

   Jangan beri izin `chmod 777` pada `./data`: isinya berupa kredensial.
2. **Pastikan network `worknet` ada.**

   ```bash
   docker network inspect worknet >/dev/null 2>&1 || docker network create worknet
   ```
3. **Buat file `.env` untuk compose.**

   ```bash
   echo "HERMES_UID=$(id -u)"                     >  .env
   echo "HERMES_GID=$(id -g)"                     >> .env
   echo "API_SERVER_KEY=$(openssl rand -hex 32)"  >> .env
   echo "TZ=Asia/Jakarta"                         >> .env
   chmod 600 .env
   ```
4. **Unduh image dan cek konfigurasi.**

   ```bash
   docker compose config -q && docker compose pull
   ```

   Tidak ada output dari `config -q` berarti file compose dan `.env` valid.
5. **Jalankan wizard setup sekali.**

   ```bash
   docker compose run --rm hermes-agent setup
   ```

   Wizard menanyakan provider model lalu menulis `./data/config.yaml` dan `./data/.env`. Kalau sumber modelnya 9Router atau endpoint lain yang kompatibel OpenAI, selesaikan wizard lalu atur provider-nya di bagian berikutnya. `run --rm` membuat container sementara yang langsung dihapus setelah wizard selesai.
6. **Start gateway.**

   ```bash
   docker compose up -d
   ```
7. **Verifikasi.**

   ```bash
   docker compose ps                      # tunggu sampai STATUS berisi (healthy), sekitar 1 menit
   docker compose logs -f hermes-agent    # Ctrl+C untuk keluar
   curl -fsS http://127.0.0.1:8642/health
   docker compose exec hermes-agent hermes   # chat lewat CLI di dalam container, keluar dengan Ctrl+D
   ```

   Perintah `hermes` yang dijalankan lewat `docker compose exec` otomatis berjalan sebagai user `hermes`, bukan root.

## Menambah custom API model

Model custom apa pun yang kompatibel OpenAI ditambahkan sebagai *named provider*: alamat dan nama model di `./data/config.yaml`, API key di `./data/.env`, lalu container di-restart. Hermes butuh model dengan context minimal 64.000 token agar tool-calling berjalan.

### Cara A: wizard `hermes model`

```bash
docker compose exec hermes-agent hermes model
# pilih: Custom endpoint (self-hosted / VLLM / etc.)
# isi:   Base URL  -> http://9router:20128/v1
#        API key   -> API key dari dashboard 9Router
#        Model     -> ID model
#        Transport -> chat_completions
docker compose restart hermes-agent
```

Wizard menulis provider ke `config.yaml` dan key ke `.env` secara otomatis. Gunakan perintah `hermes model` di terminal ini untuk menambah endpoint baru; perintah `/model` di dalam chat hanya berpindah di antara provider yang sudah terdaftar.

### Cara B: edit file manual (contoh 9Router)

1. **Buat API key di dashboard 9Router**, lalu lihat daftar ID model yang tersedia. Perintah ini memakai container `curl` sementara di `worknet`:

   ```bash
   docker run --rm --network worknet curlimages/curl -s \
     http://9router:20128/v1/models -H "Authorization: Bearer <API_KEY_9ROUTER>"
   ```
2. **Simpan API key di `./data/.env`** (tambahkan satu baris; jangan hapus isi yang sudah ada):

   ```bash
   NINEROUTER_API_KEY=<API_KEY_9ROUTER>
   ```
3. **Tambahkan provider di `./data/config.yaml`.** Tulis `ninerouter:` di bawah kunci `providers:` (buat kuncinya kalau belum ada), lalu ubah blok `model:` yang sudah ada. Jangan menulis kunci `providers:` atau `model:` dua kali: kunci YAML yang dobel diam-diam menimpa yang pertama.

   ```yaml
   providers:
     ninerouter:
       api: http://9router:20128/v1        # nama container 9Router di worknet
       key_env: NINEROUTER_API_KEY         # nama variabel di ./data/.env
       transport: chat_completions
       default_model: <ID_MODEL>
       models:
         <ID_MODEL>:
           context_length: 128000          # sesuaikan; minimal 64000
   
   model:
     provider: custom:ninerouter
     default: <ID_MODEL>
   ```
4. **Restart dan cek.**

   ```bash
   docker compose restart hermes-agent
   docker compose exec hermes-agent hermes config get model.provider   # harus: custom:ninerouter
   docker compose logs --tail 50 hermes-agent
   ```

Alternatif tanpa membuka editor: `hermes config set NINEROUTER_API_KEY <key>` (nama huruf besar disimpan ke `.env`) dan `hermes config set model.default <ID_MODEL>` (disimpan ke `config.yaml`), keduanya lewat `docker compose exec hermes-agent`.

### Contoh endpoint lain

| Sumber model | Nilai `api` | Catatan |
| --- | --- | --- |
| 9Router di `worknet` | `http://9router:20128/v1` | Hostname = nama container. |
| Layanan lain di `worknet` (mis. LiteLLM) | `http://<nama-container>:4000/v1` | Port sesuai layanan. |
| API cloud yang kompatibel OpenAI | `https://<domain-provider>/v1` | Key di `./data/.env`, nama variabel di `key_env`. |
| Ollama di host | `http://host.docker.internal:11434/v1` | Ollama harus listen di semua interface (`OLLAMA_HOST=0.0.0.0`) dan context dinaikkan (`OLLAMA_CONTEXT_LENGTH=64000`). Key boleh kosong. |
| vLLM di host | `http://host.docker.internal:8000/v1` | Jalankan vLLM dengan `--enable-auto-tool-choice --tool-call-parser hermes`. |
| Proxy yang kompatibel Anthropic | `https://<domain>/anthropic` | Pakai `transport: anthropic_messages`. |

Beberapa provider bisa didaftarkan sekaligus di bawah `providers:`. Ganti model langsung dari chat (CLI atau Telegram) dengan `/model custom:<nama-provider>:<id-model>`, misalnya `/model custom:ninerouter:<ID_MODEL>`. Variabel `OPENAI_BASE_URL` hanya berlaku untuk provider `openai-api`, jadi jangan dipakai untuk endpoint custom.

## Integrasi Telegram

Telegram butuh dua nilai, token bot dari @BotFather dan user ID numerik Anda, yang disimpan di `./data/.env`. Mode bawaannya long polling (koneksi keluar), jadi tidak ada port yang perlu dibuka.

1. **Buat bot.** Di Telegram, buka @BotFather lalu kirim `/newbot`. Isi nama tampilan, lalu username unik yang berakhiran `bot` (misalnya `kantor_hermes_bot`). Salin token yang diberikan; perlakukan seperti password. Opsional: `/setcommands` dengan isi `help`, `new`, `sethome`.
2. **Ambil user ID.** Kirim pesan ke @userinfobot (atau @get\_id\_bot) dari akun yang akan memakai bot. Catat angkanya; Hermes memakai ID numerik, bukan username.
3. **Masukkan ke Hermes.** Pilih salah satu cara.

   Cara A, wizard:

   ```bash
   docker compose exec hermes-agent hermes gateway setup
   # pilih Telegram, tempel token, isi user ID
   ```

   Cara B, edit `./data/.env` (beberapa user dipisah koma):

   ```bash
   TELEGRAM_BOT_TOKEN=123456789:AAH...
   TELEGRAM_ALLOWED_USERS=123456789,987654321
   ```
4. **Restart container** agar gateway membaca konfigurasi baru:

   ```bash
   docker compose restart hermes-agent
   docker compose logs -f hermes-agent    # cari baris koneksi Telegram
   ```
5. **Tes.** Kirim pesan langsung (DM) ke bot; balasan datang setelah model selesai memproses. Jalankan `/sethome` di chat yang ingin dijadikan tujuan hasil tugas terjadwal (cron).

**Perintah yang berguna di Telegram:** `/new` (sesi baru), `/model` (ganti model, termasuk `custom:<provider>:<model>`), `/sethome`, `/whoami`, `/help`.

**Keamanan**

- Gateway memakai default-deny: hanya ID di `TELEGRAM_ALLOWED_USERS` yang dilayani. Jangan set `GATEWAY_ALLOW_ALL_USERS=true`, karena agent bisa menjalankan perintah di dalam container.
- Token bocor: cabut lewat @BotFather dengan `/revoke`, lalu ganti `TELEGRAM_BOT_TOKEN` dan restart.
- Satu token hanya untuk satu gateway yang berjalan. Kalau token yang sama dipakai juga oleh Hermes Desktop atau server lain, Telegram mengembalikan error 409 (conflict) dan bot berhenti merespons.

**Grup Telegram**

- Privacy mode bot aktif secara default, sehingga di grup bot hanya melihat perintah `/` dan balasan ke pesannya. Untuk membaca semua pesan: @BotFather → `/mybots` → Bot Settings → Group Privacy → Turn off, lalu keluarkan dan masukkan lagi bot ke grup. Alternatifnya, jadikan bot admin grup.
- `TELEGRAM_ALLOWED_USERS` tetap berlaku di grup.
- Agar bot hanya menjawab ketika di-mention, tambahkan di `./data/config.yaml`:

  ```yaml
  telegram:
    require_mention: true
  ```

**Opsi lain**

- **Setup lewat QR:** halaman Messaging → Telegram → *Create with QR* di dashboard atau aplikasi desktop Hermes membuat bot dan mengisi kedua variabel otomatis. Di compose ini dashboard nonaktif untuk menghemat RAM; lihat bagian Operasional untuk mengaktifkannya.
- **Mode webhook:** hanya perlu kalau server tidak boleh membuat koneksi keluar terus-menerus. Isi `TELEGRAM_WEBHOOK_URL` (URL HTTPS publik) dan `TELEGRAM_WEBHOOK_SECRET` (`openssl rand -hex 32`, wajib) di `./data/.env`, buka baris port `8443:8443` di compose, dan arahkan reverse proxy ke port itu.

## Operasional harian

Semua perintah harian dijalankan dari folder compose. Perubahan di `./data/config.yaml` atau `./data/.env` baru berlaku setelah `docker compose restart hermes-agent`.

| Keperluan | Perintah |
| --- | --- |
| Status dan health | `docker compose ps` |
| Log live | `docker compose logs -f hermes-agent` |
| File log gateway | `ls ./data/logs/` |
| Chat lewat CLI | `docker compose exec hermes-agent hermes` |
| Lihat konfigurasi | `docker compose exec hermes-agent hermes config` |
| Ubah satu nilai | `docker compose exec hermes-agent hermes config set <KEY> <VALUE>` |
| Restart | `docker compose restart hermes-agent` |
| Pemakaian CPU dan RAM | `docker stats hermes-agent` |
| Stop dan hapus container (data tetap ada) | `docker compose down` |

**Update versi.** Backup dulu, lalu ganti tag di `docker-compose.yml` (misalnya `v1.0.6` ke versi berikutnya) dan jalankan:

```bash
docker compose pull && docker compose up -d
```

Saat boot, Hermes menjalankan migrasi konfigurasi dan menulis backup di samping `config.yaml` dan `.env` sebelum mengubahnya.

**Backup.** Seluruh state ada di `./data`, jadi backup cukup satu arsip. Simpan arsipnya dengan izin terbatas karena berisi kredensial.

```bash
docker compose stop
tar czf hermes-data-$(date +%F).tar.gz data
chmod 600 hermes-data-*.tar.gz
docker compose start
```

Restore: ekstrak arsip ke folder compose (menjadi `./data`), lalu `docker compose up -d`.

**Memakai API dari aplikasi lain.** API server melayani format OpenAI dengan nama model `hermes-agent` dan token `API_SERVER_KEY` dari `./.env`. Dari host gunakan `http://127.0.0.1:8642/v1`; dari container lain di `worknet` (misalnya Open WebUI) gunakan `http://hermes-agent:8642/v1`.

```bash
source .env
curl http://127.0.0.1:8642/v1/chat/completions \
  -H "Authorization: Bearer $API_SERVER_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model": "hermes-agent", "messages": [{"role": "user", "content": "Halo!"}]}'
```

API ini memberi akses ke semua tool agent, termasuk perintah terminal di dalam container. Jangan publikasikan port 8642 ke internet tanpa reverse proxy ber-HTTPS.

**Dashboard web (opsional).** Dashboard menyediakan editor `config.yaml`, pengelolaan API key, riwayat sesi, dan setup Telegram lewat QR, tetapi menambah pemakaian RAM.

1. Isi `HERMES_DASHBOARD_USER`, `HERMES_DASHBOARD_PASSWORD`, dan `HERMES_DASHBOARD_SECRET` di `./.env` (perintah `openssl` ada di `.env.example`).
2. Di `docker-compose.yml`, buka komentar empat baris `HERMES_DASHBOARD*` dan baris port `127.0.0.1:9119:9119`.
3. Jalankan `docker compose up -d`, lalu pantau `docker stats hermes-agent`. Kalau RAM mendekati 1 GB, naikkan `mem_limit` dan `memswap_limit`.
4. Dari laptop, buka lewat SSH tunnel: `ssh -L 9119:127.0.0.1:9119 user@server`, lalu akses `http://localhost:9119`.

## Troubleshooting

Hampir semua masalah terlihat di `docker compose logs --tail 100 hermes-agent`; mulai dari sana sebelum mencoba solusi di tabel.

| Gejala | Penyebab paling mungkin | Solusi |
| --- | --- | --- |
| `required variable API_SERVER_KEY is missing a value` | `./.env` belum dibuat atau kosong | Jalankan langkah 3 di bagian Setup. |
| `network worknet declared as external, but could not be found` | Network belum dibuat | `docker network create worknet` |
| `manifest unknown` saat pull | Tag salah ketik | Pastikan persis `nousresearch/hermes-agent:v1.0.6` (dengan huruf `v`). |
| Permission denied saat mengedit `./data/.env` dari host | `HERMES_UID`/`HERMES_GID` tidak sama dengan `id -u`/`id -g` | Perbaiki `./.env`, lalu `docker compose up -d`. Container menyesuaikan pemilik file saat boot. |
| Container restart terus, `docker inspect hermes-agent --format '{{.State.OOMKilled}}'` = `true` | RAM 1 GB habis | Hindari tool browser, atau naikkan `mem_limit` dan `memswap_limit` ke `2g`. |
| Status `unhealthy` | API server tidak jalan, atau `python3` tidak ada di image | Cek `curl -fsS http://127.0.0.1:8642/health` (harus `{"status": "ok"}`) dan log. Kalau `python3` tidak ditemukan, ganti test healthcheck ke `curl -f`. |
| Bot Telegram tidak membalas | Token salah, user ID tidak ada di allowlist, atau container belum di-restart | Cek `./data/.env`, restart container, lalu lihat log saat mengirim pesan ke bot. |
| Log berisi error 409 / conflict dari Telegram | Token yang sama dipakai gateway lain | Matikan gateway lain (Hermes Desktop, server lain), atau buat bot baru. |
| Bot jalan di DM, diam di grup | Privacy mode, bot belum dimasukkan ulang, atau `require_mention` aktif | Ikuti langkah grup di bagian Telegram, lalu keluarkan dan masukkan lagi bot. |
| Model custom tidak dipakai | `model.provider` bukan `custom:<nama>`, nama di `key_env` beda dengan `./data/.env`, atau `api` tanpa `/v1` | Cek `hermes config get model.provider`, samakan nama variabel, restart. |
| `9router` tidak terjangkau | 9Router tidak di `worknet` atau nama container berbeda | `docker network inspect worknet` dan pastikan `9router` terdaftar. |
| Ollama di host tidak terjangkau | Ollama hanya listen di 127.0.0.1, atau firewall | Set `OLLAMA_HOST=0.0.0.0` di host, izinkan port 11434 dari network Docker. |
| Error context terlalu kecil / tool call gagal | Context model di bawah 64.000 token | Naikkan context di server model dan isi `context_length` di provider. |

## Sumber

- [Hermes Agent docs: Docker](https://hermes-agent.nousresearch.com/docs/user-guide/docker): volume `/opt/data`, port, variabel `HERMES_UID`/`API_SERVER_*`, kebutuhan resource, update.
- [Hermes Agent docs: Telegram](https://hermes-agent.nousresearch.com/docs/user-guide/messaging/telegram): BotFather, variabel `TELEGRAM_*`, privacy mode, webhook.
- [Hermes Agent docs: Providers](https://hermes-agent.nousresearch.com/docs/integrations/providers): custom endpoint, `providers:`, `context_length`, server lokal.
- [Hermes Agent docs: API Server](https://hermes-agent.nousresearch.com/docs/user-guide/features/api-server): endpoint `/v1/chat/completions`, model `hermes-agent`.
- [Docker Hub: tag nousresearch/hermes-agent](https://hub.docker.com/r/nousresearch/hermes-agent/tags): tag `v1.0.6`.
- [Rilis Hermes Agent v1.0.6 di GitHub](https://github.com/NousResearch/hermes-agent/releases/tag/v1.0.6)
