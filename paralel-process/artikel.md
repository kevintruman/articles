# Paralel Prosess (Mengurangi Latency Proses) pada Go, Java dan NodeJS (Typescript)

Bayangkan sebuah halaman detail buku di toko buku online. Untuk menampilkan satu halaman saja, backend harus mengambil data buku, mengecek stok, memuat ulasan pembaca, dan mencari promo yang sedang berlaku. Empat panggilan, masing-masing ke service atau database yang berbeda. Kalau kita menuliskannya dengan cara paling natural (panggil satu, tunggu, panggil berikutnya, tunggu lagi), pengguna menunggu **±1,15 detik**. Kalau keempatnya dijalankan bersamaan, pengguna hanya menunggu **±0,4 detik**. Logika bisnisnya sama, datanya sama, server-nya juga sama. Yang berubah hanya *cara kita menunggu*.

Artikel ini membahas teknik itu: **paralel proses**, yaitu menjalankan beberapa pekerjaan secara bersamaan untuk memangkas *latency*. Kita mulai dari teori (apa itu paralel, apa itu *bound*, dan kenapa jenis *bound* menentukan strategi), lalu masuk ke praktik di tiga ekosistem yang paling sering dipakai di backend: **Go**, **Java**, dan **NodeJS (TypeScript)**. Setiap teknik disertai kode yang bisa langsung dijalankan dari folder [`code/`](code/), lengkap dengan output asli dari mesin penulis.

![Sequential vs Paralel](assets/01-sequential-vs-parallel.gif)

## Daftar Isi

1. [Apa Itu Paralel Proses](#1-apa-itu-paralel-proses)
2. [Memahami *Bound*: Apa yang Membatasi Kecepatan Program?](#2-memahami-bound-apa-yang-membatasi-kecepatan-program)
3. [Macam-Macam *Bound* Lainnya](#3-macam-macam-bound-lainnya)
4. [Skenario dan Cara Menjalankan Contoh](#4-skenario-dan-cara-menjalankan-contoh)
5. [Paralel Proses di Go](#5-paralel-proses-di-go)
6. [Paralel Proses di Java](#6-paralel-proses-di-java)
7. [Paralel Proses di NodeJS (TypeScript)](#7-paralel-proses-di-nodejs-typescript)
8. [Perbandingan Go, Java, dan NodeJS](#8-perbandingan-go-java-dan-nodejs)
9. [Jebakan Umum dan *Best Practice*](#9-jebakan-umum-dan-best-practice)
10. [Penutup](#10-penutup)

---

## 1. Apa Itu Paralel Proses

Secara sederhana, **paralel proses** adalah teknik mengeksekusi beberapa unit pekerjaan pada rentang waktu yang sama, alih-alih satu per satu. Tujuannya bisa dua: menyelesaikan satu permintaan lebih cepat (*latency* turun), atau menyelesaikan lebih banyak permintaan dalam waktu yang sama (*throughput* naik). Artikel ini fokus pada yang pertama.

Sebelum melangkah lebih jauh, ada beberapa istilah yang perlu diluruskan karena sering tertukar.

### 1.1 Proses, Thread, dan "Thread Ringan"

- **Proses** adalah program yang sedang berjalan, dengan ruang memori sendiri yang terisolasi dari proses lain. Membuat proses itu mahal, dan komunikasi antarproses harus lewat mekanisme khusus (pipe, socket, shared memory).
- **Thread** adalah jalur eksekusi *di dalam* sebuah proses. Thread-thread dalam satu proses berbagi memori yang sama, jadi komunikasinya murah, tetapi rawan *race condition*. Thread OS (sering disebut *platform thread* atau *kernel thread*) dijadwalkan oleh sistem operasi dan butuh memori stack yang cukup besar, biasanya dicadangkan sekitar 1 MB per thread.
- **Thread ringan** (*green thread*, *user-space thread*) adalah unit eksekusi yang dijadwalkan oleh *runtime* bahasa, bukan oleh OS. Ribuan sampai jutaan thread ringan "ditumpangkan" di atas sedikit thread OS (model **M:N**). Goroutine di Go dan *virtual thread* di Java termasuk kategori ini.

Jadi meskipun judulnya "paralel proses", dalam praktik backend modern yang kita jalankan secara bersamaan hampir selalu berupa *thread*, *goroutine*, *virtual thread*, atau *promise*, bukan proses OS. Istilah "proses" di sini dipakai dalam arti luas: **satu unit pekerjaan**.

### 1.2 Concurrency vs Parallelism

Rob Pike, salah satu perancang Go, punya kalimat yang terkenal: *"Concurrency is about dealing with lots of things at once. Parallelism is about doing lots of things at once."*

- **Concurrency (konkurensi)** adalah soal **struktur**: program disusun sebagai beberapa tugas independen yang bisa *maju bersamaan*. Pada satu core, tugas-tugas itu bergantian memakai CPU (*time-slicing*). Dari luar terlihat bersamaan, padahal di satu waktu hanya satu yang benar-benar dieksekusi.
- **Parallelism (paralelisme)** adalah soal **eksekusi**: beberapa tugas *benar-benar* berjalan di saat yang sama pada beberapa core CPU.

![Concurrency vs Parallelism](assets/02-concurrency-vs-parallelism.gif)

Perbedaan ini bukan sekadar urusan kosakata. Seperti yang akan kita lihat di bagian *bound*, untuk pekerjaan yang didominasi **menunggu** (I/O), concurrency saja sudah cukup untuk memangkas latency secara drastis, bahkan di mesin dengan satu core. Untuk pekerjaan yang didominasi **menghitung** (CPU), kita butuh parallelism sungguhan, dan percepatannya mentok di jumlah core.

Dalam artikel ini istilah "paralel proses" dipakai secara praktis: menjalankan beberapa pekerjaan independen sehingga waktu eksekusinya **saling tumpang-tindih** (*overlap*), entah lewat concurrency, parallelism, atau keduanya.

### 1.3 Matematika Sederhana Latency

Misalkan sebuah request membutuhkan *n* operasi independen dengan durasi `t₁, t₂, …, tₙ`.

```
Sequential : T = t₁ + t₂ + … + tₙ           (jumlah semua)
Paralel    : T ≈ max(t₁, t₂, …, tₙ) + overhead
```

Untuk skenario toko buku kita: sequential = 300 + 200 + 400 + 250 = **1150 ms**, paralel ≈ max(300, 200, 400, 250) = **400 ms**. Percepatannya hampir 3×, cukup dengan mengubah cara memanggil.

Masalahnya, operasi di dunia nyata jarang benar-benar independen. Data penulis, misalnya, baru bisa diambil setelah kita tahu `authorId` dari data buku. Hubungan ketergantungan seperti ini membentuk **graf dependensi** (DAG), dan latency minimum ditentukan oleh **critical path**, yaitu jalur terpanjang di graf tersebut:

```
            ┌── stock (200) ──────────────┐
request ────┼── review (400) ─────────────┼──► response
            ├── promo (250) ──────────────┤
            └── book (300) ──► author (150)┘
critical path = book → author = 450 ms
```

Paralelisasi yang baik bukan berarti "jalankan semuanya bersamaan", melainkan **mengeksekusi setiap cabang segera setelah dependensinya terpenuhi**, sehingga total waktu mendekati critical path.

### 1.4 Hukum Amdahl: Batas Atas Percepatan

Tahun 1967 Gene Amdahl merumuskan batas teoretis percepatan program yang diparalelkan. Jika `p` adalah porsi pekerjaan yang bisa diparalelkan dan `N` adalah jumlah unit eksekusi:

```
Speedup(N) = 1 / ((1 − p) + p / N)
```

Kalau 80% pekerjaan bisa diparalelkan (`p = 0.8`) dan kita punya 4 core, percepatannya `1 / (0.2 + 0.2) = 2.5×`, bukan 4×. Bahkan dengan core tak terhingga pun percepatannya mentok di `1 / 0.2 = 5×`. Bagian yang **serial** (parsing request, menggabungkan hasil, menulis response) selalu menjadi pembatas.

Ada dua pelajaran praktis dari sini. Pertama, jangan berharap linear: menambah thread dua kali lipat jarang menghasilkan dua kali lebih cepat. Kedua, perkecil bagian serial. Kadang lebih untung memangkas satu langkah serial 100 ms daripada memparalelkan langkah lain yang sudah cepat.

### 1.5 Hukum Little: Berapa Banyak yang Berjalan Bersamaan?

Hukum Little dari teori antrian memberi hubungan sederhana antara *throughput* (λ), latency (W), dan jumlah pekerjaan yang sedang berjalan bersamaan (L):

```
L = λ × W
```

Jika service kita menerima 200 request/detik dan setiap request rata-rata butuh 0,4 detik, maka pada satu waktu ada `200 × 0.4 = 80` request yang sedang diproses. Angka ini berguna untuk menentukan ukuran *thread pool*, *connection pool* database, atau batas *concurrency* ke service lain. Kalau pool-nya lebih kecil dari L, request akan mengantri dan latency naik. Kalau pool-nya jauh lebih besar, kita hanya membuang memori.

---

## 2. Memahami *Bound*: Apa yang Membatasi Kecepatan Program?

Dalam istilah performa, **bound** berarti *"dibatasi oleh"*. Sebuah program disebut **X-bound** jika waktu eksekusinya didominasi oleh sumber daya X. Dengan kata lain, X adalah **bottleneck**: kalau X dipercepat, program ikut lebih cepat; kalau sumber daya lain yang dipercepat, hampir tidak ada bedanya.

Analogi dapur restoran cukup membantu. Kecepatan dapur bisa dibatasi oleh kecepatan tangan koki (CPU), lamanya menunggu oven atau kiriman bahan dari pemasok (I/O), sempitnya meja kerja sehingga koki sering bolak-balik ke gudang (memori), atau antrean di satu-satunya wastafel yang dipakai bergantian (*lock*). Menambah koki hanya membantu kalau masalahnya memang di tangan koki. Kalau masalahnya oven, menambah koki justru membuat dapur makin sesak.

Inilah alasan mengapa **mengenali jenis bound adalah langkah pertama sebelum memparalelkan apa pun**. Strategi yang benar untuk satu jenis bound bisa sia-sia, bahkan merugikan, untuk jenis yang lain.

### 2.1 I/O-Bound

Sebuah pekerjaan disebut **I/O-bound** jika sebagian besar waktunya habis untuk **menunggu operasi input/output selesai**: query ke database, HTTP call ke service lain, membaca file, mengirim pesan ke message broker, atau memanggil API pihak ketiga. Selama menunggu, CPU praktis tidak melakukan apa-apa untuk pekerjaan tersebut.

Seberapa timpang perbandingannya? Berikut orde besaran latency yang sering dikutip (dipopulerkan oleh Jeff Dean, angkanya bervariasi per hardware, tetapi skalanya tetap relevan):

| Operasi                                  | Orde latency    | Kalau 1 ns = 1 detik |
| ---------------------------------------- | --------------- | -------------------- |
| Akses cache L1                           | ~1 ns           | 1 detik              |
| Akses memori utama (RAM)                 | ~100 ns         | ~1,5 menit           |
| Random read SSD (NVMe)                   | ~20–100 µs      | ~6 jam – 1 hari      |
| Round trip jaringan di satu data center  | ~500 µs         | ~6 hari              |
| Query database sederhana via jaringan    | ~1–5 ms         | ~2–8 minggu          |
| Round trip antarbenua                    | ~150 ms         | ~5 tahun             |

Ketika satu HTTP call butuh 200 ms, CPU modern bisa mengeksekusi ratusan juta instruksi dalam rentang waktu tersebut. Jadi untuk endpoint backend pada umumnya (yang kerjanya "ambil data dari sana-sini, gabungkan, kirim balik"), porsi waktu CPU sering kali kurang dari 10%. Sisanya menunggu.

![I/O-bound](assets/03-io-bound.gif)

Animasi di atas memperlihatkan dua hal penting tentang I/O-bound:

1. **Satu request saja sudah membuat CPU banyak menganggur.** Dari 400 ms, CPU hanya sibuk 60 ms (15%).
2. **Concurrency mengisi waktu tunggu itu.** Ketika tiga request berjalan bersamaan pada **satu core yang sama**, total waktunya hanya ±440 ms, bukan 1200 ms. Kita tidak butuh core tambahan; kita hanya butuh cara agar CPU tidak ikut "diam" saat menunggu.

Bagaimana runtime bisa melakukannya? Sistem operasi modern menyediakan mekanisme **I/O non-blocking** dan notifikasi event (`epoll` di Linux, `kqueue` di macOS/BSD, IOCP di Windows). Runtime memanfaatkannya dengan cara berbeda:

- **Go** punya *netpoller*: goroutine yang menunggu socket "diparkir", dan thread OS-nya dipakai goroutine lain.
- **Java 21+** dengan *virtual thread*: saat virtual thread memanggil operasi blocking, JVM melepasnya dari *carrier thread* sehingga carrier itu bisa menjalankan virtual thread lain.
- **NodeJS** dengan *event loop* + libuv: kode JavaScript hanya memulai I/O dan mendaftarkan callback; menunggunya dikerjakan OS.

Strateginya untuk I/O-bound: **concurrency**, sering kali dengan jumlah tugas bersamaan jauh lebih banyak daripada jumlah core. Batasannya bukan CPU, melainkan kapasitas pihak yang kita tunggu (koneksi database, rate limit API, dan sebagainya).

I/O-bound sendiri bisa dipecah lagi:

- **Network I/O-bound**: menunggu jaringan (HTTP, gRPC, database remote). Ini jenis yang paling umum di microservice.
- **Disk I/O-bound**: menunggu storage (membaca file besar, menulis log, database lokal). Batasnya adalah IOPS dan throughput disk.

---

## 3. Macam-Macam *Bound* Lainnya

### 3.1 CPU-Bound

Pekerjaan **CPU-bound** menghabiskan sebagian besar waktunya untuk **komputasi**: kompresi, enkripsi, hashing password (bcrypt/argon2), resize gambar, parsing JSON berukuran besar, kalkulasi statistik, atau sekadar loop berat. CPU sibuk hampir 100%, dan satu-satunya cara agar lebih cepat (selain memperbaiki algoritma) adalah membagi pekerjaan ke **beberapa core**.

Ciri pentingnya: **percepatan mentok di jumlah core fisik.** Menjalankan 512 goroutine untuk pekerjaan CPU di mesin 8 core tidak membuatnya 512× lebih cepat. Yang terjadi justru tambahan overhead penjadwalan. Contoh nyata dari [`code/go/05-cpu-bound`](code/go/05-cpu-bound/main.go) di laptop 8 core (4 *performance* + 4 *efficiency core*):

```
GOMAXPROCS = 8 core

goroutine=1     prima=539777  waktu=397ms    speedup=1.00x
goroutine=2     prima=539777  waktu=241ms    speedup=1.65x
goroutine=8     prima=539777  waktu=92ms     speedup=4.30x
goroutine=32    prima=539777  waktu=104ms    speedup=3.81x
goroutine=512   prima=539777  waktu=105ms    speedup=3.76x
```

Perhatikan dua hal. Pertama, 8 goroutine "hanya" memberi 4,3×, bukan 8×, karena separuh core-nya adalah *efficiency core* yang lebih lambat dan potongan pekerjaannya tidak sama berat (angka besar butuh lebih banyak pembagian untuk dicek prima). Ini Hukum Amdahl dan heterogenitas hardware di dunia nyata. Kedua, setelah melewati jumlah core, menambah goroutine tidak menambah kecepatan sama sekali.

### 3.2 Memory-Bound

Pekerjaan **memory-bound** dibatasi oleh **kecepatan memindahkan data antara RAM dan CPU**, bukan oleh kecepatan menghitung. CPU sebenarnya siap bekerja, tetapi terus menunggu data datang dari memori (*cache miss*). Ingat tabel tadi: akses RAM ~100× lebih lambat dari akses cache L1.

Contohnya: menelusuri array berukuran gigabyte, operasi matriks besar tanpa *tiling*, menelusuri *linked list* atau struktur pohon yang node-nya tersebar di memori (*pointer chasing*), atau agregasi pada struktur data yang tidak *cache-friendly*.

Memparalelkan pekerjaan memory-bound sering mengecewakan karena **bandwidth memori dipakai bersama oleh semua core**. Empat thread yang semuanya menunggu RAM hanya akan berebut jalur yang sama. Strategi yang lebih efektif adalah memperbaiki *data locality*: menyusun data secara berurutan (array of struct → struct of array), memproses data dalam blok yang muat di cache, dan mengurangi alokasi objek kecil yang tersebar.

Varian yang masih satu keluarga:

- **Cache-bound**: data muat di cache L2/L3, sehingga kecepatan dibatasi oleh bandwidth cache. Masih jauh lebih baik daripada memory-bound.
- **False sharing**: dua thread menulis ke variabel berbeda yang kebetulan berada di *cache line* yang sama (biasanya 64 byte), sehingga cache line itu terus "dioper" antar-core. Itu sebabnya di contoh Go kita menghitung di variabel lokal dulu lalu menulis ke slice sekali di akhir.
- **Memory-capacity-bound**: data tidak muat di RAM sehingga OS melakukan *swapping* ke disk. Ini sebenarnya berubah menjadi disk I/O-bound, dan performanya bisa turun ribuan kali.

### 3.3 Network-Bandwidth-Bound

Berbeda dengan *network latency* (waktu tunggu per request, yang merupakan I/O-bound klasik), **bandwidth-bound** terjadi ketika **pipa jaringannya sudah penuh**. Misalnya saat mengunduh atau mengunggah file besar, melakukan replikasi data, atau streaming video. Membuka koneksi paralel bisa membantu sampai pipa penuh. Setelah itu, menambah paralelisme tidak memberi apa-apa selain kemacetan. Solusinya ada di level data: kompresi, format yang lebih ringkas (Protobuf, Avro), atau mengirim lebih sedikit data.

### 3.4 Contention-Bound (Lock-Bound)

Program **contention-bound** dibatasi oleh **perebutan sumber daya bersama**: *mutex*, *row lock* di database, *connection pool* yang terlalu kecil, atau satu objek yang diakses semua thread. Ciri khasnya membingungkan: CPU rendah, I/O rendah, tetapi latency tinggi, karena thread-thread sibuk mengantri.

Di sini menambah thread **memperburuk** keadaan, karena antrean makin panjang dan biaya *context switch* bertambah. Strateginya: perkecil *critical section*, pecah lock (*lock striping*/*sharding*), gunakan struktur data *lock-free* atau *concurrent* (`sync.Map`, `ConcurrentHashMap`, `LongAdder`), atau desain ulang agar tidak ada state bersama.

### 3.5 GPU-Bound dan Lainnya

Untuk melengkapi: **GPU-bound** (rendering grafis, training/inferensi model ML, dibatasi kemampuan GPU), dan **rate-limit-bound** (dibatasi kuota pihak ketiga, misalnya API pembayaran yang hanya mengizinkan 100 request/detik). Yang terakhir ini sering terlupakan: secepat apa pun kode kita, kalau downstream membatasi 100 rps, paralelisme di atas itu hanya menghasilkan error `429 Too Many Requests`.

### 3.6 Ringkasan dan Cara Mengidentifikasi

| Bound          | Bottleneck                   | Ciri saat diobservasi                    | Strategi utama                                  |
| -------------- | ---------------------------- | ---------------------------------------- | ----------------------------------------------- |
| **I/O**        | Menunggu DB/jaringan/disk    | CPU rendah, latency tinggi               | Concurrency (bisa jauh > jumlah core), timeout  |
| **CPU**        | Komputasi                    | CPU ~100% per core                       | Paralel sebanyak jumlah core, perbaiki algoritma |
| **Memory**     | Bandwidth/latency RAM        | CPU "sibuk" tapi IPC rendah, cache miss tinggi | Data locality, struktur cache-friendly     |
| **Bandwidth**  | Kapasitas jaringan/disk      | Throughput jaringan mentok di batas link | Kompresi, kurangi ukuran data                   |
| **Contention** | Lock/pool bersama            | CPU & I/O rendah, banyak thread *waiting* | Perkecil critical section, sharding, lock-free |
| **Rate limit** | Kuota downstream             | Error 429, throttling                    | Batasi concurrency, antrian, backoff            |

Cara paling sederhana mengidentifikasinya adalah **mengukur, bukan menebak**:

- Lihat utilisasi CPU (`top`, `htop`, dashboard container). Latency tinggi dengan CPU rendah hampir pasti I/O-bound atau contention-bound.
- Gunakan profiler. Di Go ada `pprof` (CPU profile, block profile, mutex profile) dan `go tool trace`. Di Java ada Java Flight Recorder (JFR) dan async-profiler. Di NodeJS ada `node --cpu-prof`, Chrome DevTools, dan clinic.js.
- Pakai *distributed tracing* (OpenTelemetry). Waterfall span-nya langsung memperlihatkan panggilan mana yang berurutan padahal bisa diparalelkan.

Untuk menentukan ukuran thread pool pada beban campuran, Brian Goetz dalam *Java Concurrency in Practice* memberi rumus:

```
N_threads = N_cpu × U_cpu × (1 + W / C)
```

`U_cpu` adalah target utilisasi CPU (0–1), `W` waktu tunggu, dan `C` waktu komputasi. Untuk request kita yang menunggu 180 ms dan menghitung 20 ms di mesin 8 core dengan target utilisasi 100%: `8 × 1 × (1 + 180/20) = 80` thread. Untuk pekerjaan CPU-bound murni (`W ≈ 0`), hasilnya ≈ jumlah core. Rumus ini juga menjelaskan mengapa *virtual thread* dan goroutine begitu cocok untuk I/O-bound: kita tidak perlu lagi menghitung ukuran pool, cukup buat satu unit per tugas.

---

## 4. Skenario dan Cara Menjalankan Contoh

Semua contoh kode memakai skenario yang sama agar mudah dibandingkan antarbahasa:

| Service          | Latency simulasi | Keterangan                                   |
| ---------------- | ---------------- | -------------------------------------------- |
| `book-service`   | 300 ms           | data utama buku                              |
| `stock-service`  | 200 ms           | stok gudang                                  |
| `review-service` | 400 ms           | ulasan pembaca (paling lambat)               |
| `promo-service`  | 250 ms           | ada varian yang gagal `503` setelah 150 ms   |
| `author-service` | 150 ms           | butuh `authorId` dari `book-service`         |

Latency disimulasikan dengan *sleep/timer* yang tidak memakai CPU, persis seperti menunggu response jaringan. Struktur foldernya:

```
paralel-process/
├── artikel.md                 ← artikel ini
├── assets/                    ← animasi GIF + script generator-nya
└── code/
    ├── README.md              ← cara menjalankan semua contoh
    ├── go/                    ← Go 1.25+
    ├── java/core/             ← Java 21+ (Structured Concurrency: Java 25 preview)
    ├── java/spring-async/     ← Spring Boot 3.5 + Maven
    └── nodejs/                ← Node 22.18+/24 (TypeScript dijalankan langsung)
```

Sebagai baseline, ini output versi sequential di Go ([`00-sequential`](code/go/00-sequential/main.go)). Versi Java dan NodeJS menghasilkan pola yang sama:

```
[+    0ms] book-service     mulai
[+  301ms] book-service     selesai (300ms)
[+  301ms] stock-service    mulai
[+  503ms] stock-service    selesai (200ms)
[+  503ms] review-service   mulai
[+  904ms] review-service   selesai (400ms)
[+  905ms] promo-service    mulai
[+ 1156ms] promo-service    selesai (250ms)

Hasil : "Belajar Concurrency" | stok=17 | review=2 | promo=HEMAT10 (-10%)
Total : 1.157s (sequential)
```

Setiap service baru dimulai setelah service sebelumnya selesai. Target kita: membuat keempatnya mulai di `+0ms`.

![Fan-out / Fan-in](assets/04-fan-out-fan-in.gif)

Pola yang akan kita implementasikan berulang kali disebut **fan-out / fan-in**: satu request dipecah (*fan-out*) menjadi beberapa panggilan paralel, lalu hasilnya dikumpulkan kembali (*fan-in*). Yang berbeda di tiap teknik adalah cara menangani tiga pertanyaan penting:

1. **Bagaimana hasil dikumpulkan?**
2. **Apa yang terjadi kalau salah satu gagal?** Apakah semua ikut gagal (*fail-fast*), atau halaman tetap tampil dengan data parsial (*graceful degradation*)?
3. **Bagaimana membatalkan pekerjaan yang sudah tidak diperlukan?** (*cancellation*)

---
## 5. Paralel Proses di Go

Go dirancang dengan concurrency sebagai warga kelas satu. Unit dasarnya adalah **goroutine**: fungsi yang berjalan secara konkuren, dibuat cukup dengan kata kunci `go`. Goroutine sangat murah. Stack awalnya hanya sekitar 2 KB dan bisa tumbuh atau menyusut sesuai kebutuhan, sehingga menjalankan ratusan ribu goroutine adalah hal yang wajar.

Di balik layar, runtime Go memakai penjadwal **G-M-P**: *G* (goroutine) dijalankan oleh *M* (thread OS) yang memegang *P* (processor logis). Jumlah P sama dengan `GOMAXPROCS`, yang secara default bernilai jumlah core. Sejak Go 1.25, di Linux nilainya juga memperhitungkan batas CPU dari cgroup, jadi lebih akurat di dalam container. Ketika goroutine menunggu jaringan, ia diparkir oleh *netpoller*, dan M-nya langsung mengambil goroutine lain. Kode kita tetap terlihat *blocking* dan mudah dibaca, sementara runtime mengurus sisanya.

Filosofi Go terangkum dalam pepatah: *"Don't communicate by sharing memory; share memory by communicating."* Karena itu Go menyediakan dua keluarga alat: sinkronisasi berbasis memori (`sync`) dan komunikasi berbasis **channel**.

### 5.1 `sync.WaitGroup`: Menunggu Sekumpulan Goroutine

`sync.WaitGroup` adalah penghitung (*counter*) yang aman diakses banyak goroutine. `Add(n)` menambah counter, `Done()` menguranginya, dan `Wait()` memblok sampai counter kembali nol.

```go
// code/go/01-waitgroup/main.go
func fetchClassic(ctx context.Context, id string) (sim.BookDetail, error) {
	var (
		wg     sync.WaitGroup
		detail sim.BookDetail
		promo  sim.Promo
		errs   [4]error // setiap goroutine menulis ke slot miliknya sendiri → tidak ada race
	)

	wg.Add(4) // harus dipanggil SEBELUM goroutine dijalankan
	go func() {
		defer wg.Done()
		detail.Book, errs[0] = sim.GetBook(ctx, id)
	}()
	go func() {
		defer wg.Done()
		detail.Stock, errs[1] = sim.GetStock(ctx, id)
	}()
	go func() {
		defer wg.Done()
		detail.Reviews, errs[2] = sim.GetReviews(ctx, id)
	}()
	go func() {
		defer wg.Done()
		promo, errs[3] = sim.GetPromo(ctx, id)
	}()
	wg.Wait() // blok sampai counter kembali ke 0

	if err := errors.Join(errs[:]...); err != nil {
		return sim.BookDetail{}, err
	}
	detail.Promo = &promo
	return detail, nil
}
```

Sejak **Go 1.25**, ada method `WaitGroup.Go` yang otomatis melakukan `Add(1)` dan `defer Done()`, sehingga kesalahan klasik seperti lupa `Done()` atau memanggil `Add` di dalam goroutine tidak bisa terjadi lagi:

```go
wg.Go(func() { detail.Book, errs[0] = sim.GetBook(ctx, id) })
wg.Go(func() { detail.Stock, errs[1] = sim.GetStock(ctx, id) })
wg.Go(func() { detail.Reviews, errs[2] = sim.GetReviews(ctx, id) })
wg.Go(func() { promo, errs[3] = sim.GetPromo(ctx, id) })
wg.Wait()
```

Output:

```
=== WaitGroup.Go (Go 1.25+) ===
[+    0ms] book-service     mulai
[+    0ms] stock-service    mulai
[+    0ms] review-service   mulai
[+    0ms] promo-service    mulai
[+  201ms] stock-service    selesai (200ms)
[+  251ms] promo-service    selesai (250ms)
[+  301ms] book-service     selesai (300ms)
[+  401ms] review-service   selesai (400ms)
Hasil : "Belajar Concurrency" | stok=17 | review=2 | promo=HEMAT10 (-10%)
Total : 401ms
```

Dari 1157 ms turun menjadi 401 ms. Keempat service mulai di `+0ms` dan total waktunya sama dengan service terlambat.

Perhatikan cara hasil dikumpulkan. Setiap goroutine menulis ke **lokasi memori yang berbeda** (field struct yang berbeda, index array yang berbeda), sehingga tidak ada *data race*. `wg.Wait()` juga menjamin relasi *happens-before*: semua tulisan di goroutine terlihat oleh goroutine pemanggil setelah `Wait()` kembali. Kalau beberapa goroutine perlu menulis ke variabel yang sama (misalnya `append` ke satu slice), wajib dilindungi `sync.Mutex`. Selalu jalankan `go run -race` atau `go test -race` untuk memastikannya.

**Fungsi:** menunggu sekumpulan goroutine selesai.

**Kelebihan:**
- Bagian dari standard library, tanpa dependensi.
- Overhead paling kecil dan konsepnya paling sederhana.
- Fleksibel. Cocok untuk *fire-and-wait* yang tidak butuh propagasi error.

**Keterbatasan:**
- Tidak ada propagasi error. Kita harus mengumpulkan error sendiri (di sini dengan `errors.Join`).
- Tidak ada pembatalan otomatis. Kalau satu goroutine gagal, yang lain tetap berjalan sampai selesai.
- Tidak ada pembatasan jumlah goroutine.

### 5.2 `errgroup`: WaitGroup + Error + Cancellation

Package [`golang.org/x/sync/errgroup`](https://pkg.go.dev/golang.org/x/sync/errgroup) menjawab tiga keterbatasan WaitGroup sekaligus. `errgroup.WithContext` mengembalikan *group* dan `context` turunan yang **otomatis dibatalkan begitu ada satu goroutine yang mengembalikan error**. `Wait()` mengembalikan error pertama tersebut.

```go
// code/go/02-errgroup/main.go
func fetchDetail(ctx context.Context, id string, getPromo promoFunc) (sim.BookDetail, error) {
	// ctx turunan akan otomatis dibatalkan begitu ada satu goroutine yang return error.
	g, ctx := errgroup.WithContext(ctx)

	var (
		detail sim.BookDetail
		promo  sim.Promo
	)

	g.Go(func() (err error) {
		detail.Book, err = sim.GetBook(ctx, id)
		return err
	})
	g.Go(func() (err error) {
		detail.Stock, err = sim.GetStock(ctx, id)
		return err
	})
	g.Go(func() (err error) {
		detail.Reviews, err = sim.GetReviews(ctx, id)
		return err
	})
	g.Go(func() (err error) {
		promo, err = getPromo(ctx, id)
		return err
	})

	// Wait mengembalikan error PERTAMA yang terjadi (bukan semua error).
	if err := g.Wait(); err != nil {
		return sim.BookDetail{}, err
	}
	detail.Promo = &promo
	return detail, nil
}
```

Keunggulan errgroup baru terlihat saat ada yang gagal. Pada skenario kedua, `promo-service` mengembalikan `503` setelah 150 ms:

```
=== Skenario 2: promo-service gagal → sisanya dibatalkan ===
[+    0ms] review-service   mulai
[+    0ms] book-service     mulai
[+    0ms] promo-service    mulai
[+    0ms] stock-service    mulai
[+  151ms] promo-service    GAGAL: promo-service: 503 service unavailable
[+  151ms] review-service   DIBATALKAN: context canceled
[+  151ms] book-service     DIBATALKAN: context canceled
[+  151ms] stock-service    DIBATALKAN: context canceled
Error : promo-service: 503 service unavailable
Total : 151ms (tidak perlu menunggu review 400ms)
```

Begitu promo gagal di 151 ms, tiga service lainnya langsung berhenti. Request gagal dalam 151 ms, bukan 400 ms, dan yang lebih penting, kita tidak membuang resource untuk pekerjaan yang hasilnya tidak akan dipakai. Satu syarat penting: **fungsi yang dipanggil harus menghormati `ctx`**. `http.NewRequestWithContext`, `db.QueryContext`, dan klien gRPC sudah melakukannya. Fungsi buatan sendiri perlu memeriksa `ctx.Done()`, seperti yang dilakukan `sim.io` di contoh ini.

errgroup juga punya `SetLimit(n)` untuk membatasi jumlah goroutine aktif. `g.Go` akan memblok jika sudah ada `n` goroutine yang berjalan:

```go
func fetchMany(ctx context.Context, ids []string, limit int) ([]sim.Stock, error) {
	g, ctx := errgroup.WithContext(ctx)
	g.SetLimit(limit) // g.Go akan blok jika sudah ada `limit` goroutine aktif

	results := make([]sim.Stock, len(ids)) // tiap goroutine menulis index-nya sendiri
	for i, id := range ids {
		g.Go(func() (err error) {
			results[i], err = sim.GetStock(ctx, id)
			return err
		})
	}
	return results, g.Wait()
}
```

```
=== Skenario 3: 8 request dengan SetLimit(3) ===
...
Hasil : 8 stok | err: <nil>
Total : 602ms (ceil(8/3) gelombang × 200ms)
```

Catatan kecil: sejak Go 1.22 variabel loop (`i`, `id`) dibuat baru di setiap iterasi, jadi closure di atas aman tanpa trik `i := i`.

**Fungsi:** menjalankan sekumpulan goroutine dengan propagasi error dan pembatalan bersama.

**Kelebihan:**
- *Fail-fast* dengan pembatalan otomatis lewat `context`.
- `SetLimit` untuk *bounded concurrency* dan `TryGo` untuk percobaan non-blocking.
- API-nya ringkas dan menjadi standar de facto di codebase Go produksi.

**Keterbatasan:**
- Hanya error **pertama** yang dikembalikan. Kalau butuh semua error, kumpulkan sendiri.
- Pembatalan bersifat kooperatif. Fungsi yang tidak memeriksa `ctx` tetap berjalan sampai selesai.
- Perlu dependensi `golang.org/x/sync` (resmi dari tim Go, tetapi di luar standard library).

### 5.3 Channel Fan-out / Fan-in dengan Deadline

WaitGroup dan errgroup bersifat "semua atau tidak sama sekali". Bagaimana kalau kita ingin halaman tetap tampil walaupun sebagian data terlambat? Misalnya kita memberi **anggaran waktu 350 ms**. Data yang datang dalam 350 ms ditampilkan, sisanya diabaikan. Untuk kebutuhan seperti ini, **channel** dan `select` adalah alat yang paling ekspresif.

```go
// code/go/03-channel-fanin/main.go
ctx, cancel := context.WithTimeout(context.Background(), 350*time.Millisecond)
defer cancel()

// Buffered sebesar jumlah task: goroutine yang terlambat tetap bisa
// mengirim hasil walaupun main sudah berhenti membaca → tidak ada goroutine leak.
results := make(chan result, len(tasks))

// FAN-OUT: satu goroutine per task.
for name, fn := range tasks {
	go func() {
		v, err := fn(ctx)
		results <- result{source: name, value: v, err: err}
	}()
}

// FAN-IN: kumpulkan hasil sampai semua datang ATAU deadline habis.
var detail sim.BookDetail
collect:
for range len(tasks) {
	select {
	case r := <-results:
		if r.err != nil {
			continue // error per service tidak menggagalkan seluruh halaman
		}
		switch v := r.value.(type) {
		case sim.Book:
			detail.Book = v
		case sim.Stock:
			detail.Stock = v
		case []sim.Review:
			detail.Reviews = v
		case sim.Promo:
			detail.Promo = &v
		}
	case <-ctx.Done():
		break collect
	}
}
```

Output:

```
[+    0ms] stock-service    mulai
[+    0ms] book-service     mulai
[+    0ms] promo-service    mulai
[+    0ms] review-service   mulai
[+  201ms] stock-service    selesai (200ms)
[+  251ms] promo-service    selesai (250ms)
[+  301ms] book-service     selesai (300ms)
[+  351ms] review-service   DIBATALKAN: context deadline exceeded

Hasil  : "Belajar Concurrency" | stok=17 | review=0 | promo=HEMAT10 (-10%)
Absen  : [reviews]
Total  : 351ms (dibatasi deadline 350ms)
```

Halaman tampil dalam 351 ms tanpa bagian review. Bagian review bisa dimuat belakangan oleh frontend (*lazy load*). Inilah *graceful degradation*: performa dijaga dengan mengorbankan data yang sifatnya opsional.

Ada satu detail yang sering jadi sumber bug: **ukuran buffer channel**. Kalau channel `results` tidak di-buffer, goroutine `review` yang selesai setelah deadline akan memblok selamanya saat mengirim ke channel, karena tidak ada lagi yang membaca. Itulah **goroutine leak**: goroutine yang tidak pernah berakhir dan memorinya tidak pernah dibebaskan. Buffer sebesar jumlah task menjamin setiap goroutine selalu bisa mengirim lalu selesai.

**Fungsi:** mengalirkan hasil dari banyak goroutine ke satu titik pengumpulan dengan kontrol penuh atas waktu dan urutan.

**Kelebihan:**
- Paling fleksibel: hasil bisa diproses **segera saat datang** (*streaming*), bukan menunggu semuanya.
- `select` memudahkan kombinasi timeout, deadline, dan pembatalan.
- Cocok untuk *graceful degradation*, *pipeline*, dan pola "ambil yang tercepat".

**Keterbatasan:**
- Lebih verbose dan butuh disiplin: ukuran buffer, siapa yang menutup channel, dan kapan berhenti membaca.
- Salah desain bisa berujung *deadlock* atau *goroutine leak*.

### 5.4 Worker Pool dan Semaphore: Membatasi Concurrency

Satu goroutine per task memang murah untuk Go, tetapi **belum tentu murah untuk pihak yang kita panggil**. Membuka 10.000 goroutine yang masing-masing melakukan query akan menghabiskan *connection pool* database, dan mengirim 10.000 email sekaligus bisa membuat SMTP server menolak koneksi. Di sinilah kita butuh **bounded concurrency**.

![Worker Pool](assets/05-worker-pool.gif)

Pola klasiknya adalah **worker pool**: N goroutine tetap (worker) yang membaca pekerjaan dari satu channel.

```go
// code/go/04-worker-pool/main.go
func workerPool(jobs []job, workers int) []outcome {
	jobCh := make(chan job)
	outCh := make(chan outcome, len(jobs))

	var wg sync.WaitGroup
	for w := 1; w <= workers; w++ {
		wg.Go(func() {
			for j := range jobCh { // berhenti otomatis saat jobCh ditutup
				sendEmail(fmt.Sprintf("worker-%d", w), j)
				outCh <- outcome{jobID: j.id, workerID: w}
			}
		})
	}

	for _, j := range jobs {
		jobCh <- j
	}
	close(jobCh) // sinyal "tidak ada pekerjaan lagi"
	wg.Wait()
	close(outCh)

	var out []outcome
	for o := range outCh {
		out = append(out, o)
	}
	return out
}
```

Alternatifnya adalah **semaphore**: satu goroutine per task, tetapi hanya N yang boleh masuk ke bagian kritis secara bersamaan. Go menyediakan `golang.org/x/sync/semaphore`, atau bisa juga memakai buffered channel `make(chan struct{}, N)` sebagai semaphore sederhana.

```go
func weightedSemaphore(ctx context.Context, jobs []job, limit int64) error {
	sem := semaphore.NewWeighted(limit)
	var wg sync.WaitGroup

	for _, j := range jobs {
		if err := sem.Acquire(ctx, 1); err != nil { // blok jika slot penuh
			return err
		}
		wg.Go(func() {
			defer sem.Release(1)
			sendEmail(fmt.Sprintf("goroutine-%02d", j.id), j)
		})
	}
	wg.Wait()
	return nil
}
```

```
=== Worker pool (4 worker, 12 job) ===
[+    0ms] worker-1         kirim ke user01@mail.test
[+    0ms] worker-4         kirim ke user04@mail.test
[+    0ms] worker-2         kirim ke user03@mail.test
[+    0ms] worker-3         kirim ke user02@mail.test
[+  101ms] worker-3         kirim ke user05@mail.test
...
Terkirim: 12 email | Total: 303ms (12 job / 4 worker × 100ms)
```

Kedua pola memberi hasil yang sama (12 job selesai dalam 3 "gelombang"), tetapi karakternya berbeda. Worker pool menjaga jumlah goroutine tetap (cocok saat worker punya state mahal, misalnya koneksi yang dipakai ulang). Semaphore lebih ringkas dan mendukung *weighted acquire*, misalnya job besar mengambil 3 slot dan job kecil 1 slot. Untuk kasus sederhana, `errgroup.SetLimit` dari bagian 5.2 sering kali sudah cukup.

**Fungsi:** membatasi jumlah pekerjaan yang berjalan bersamaan.

**Kelebihan:**
- Melindungi downstream (database, API, SMTP) dari banjir request.
- Memberi *back-pressure* alami: produsen melambat jika worker penuh.
- Penggunaan memori dan koneksi menjadi dapat diprediksi.

**Keterbatasan:**
- Ukuran pool harus ditentukan (pakai Hukum Little atau rumus Goetz sebagai titik awal, lalu ukur).
- Kode lebih panjang dibanding satu goroutine per task.

### 5.5 Ringkasan Go

| Teknik                  | Pakai saat…                                         | Error & cancel            |
| ----------------------- | --------------------------------------------------- | ------------------------- |
| `sync.WaitGroup`        | Menunggu beberapa goroutine, error ditangani sendiri | Manual                    |
| `errgroup`              | Semua harus sukses, gagal satu → batalkan semua     | Otomatis via `context`    |
| Channel + `select`      | Hasil parsial, streaming, deadline per request       | Fleksibel, manual         |
| Worker pool / semaphore | Ribuan item, downstream punya batas kapasitas        | Manual / via `context`    |
| Goroutine + `GOMAXPROCS`| CPU-bound, bagi pekerjaan sebanyak jumlah core       | Manual                    |

---
## 6. Paralel Proses di Java

Java punya sejarah concurrency yang panjang, dan setiap generasinya menambah lapisan abstraksi baru:

| Tahun | Versi    | Fitur                                                  |
| ----- | -------- | ------------------------------------------------------ |
| 1996  | Java 1.0 | `Thread`, `synchronized`, `wait/notify`                |
| 2004  | Java 5   | `java.util.concurrent`: `ExecutorService`, `Future`    |
| 2011  | Java 7   | `ForkJoinPool` (*work-stealing*)                       |
| 2014  | Java 8   | `CompletableFuture`, *parallel stream*                 |
| 2023  | Java 21  | **Virtual Thread** (JEP 444), final                    |
| 2025  | Java 24  | Virtual thread tidak lagi *pinned* saat `synchronized` (JEP 491) |
| 2025  | Java 25  | Structured Concurrency, masih *preview* (JEP 505)      |

Di Java, `Thread` klasik adalah **platform thread**: satu objek `Thread` sama dengan satu thread OS (model 1:1). Thread seperti ini mahal. Ia mencadangkan memori stack sekitar 1 MB, pembuatannya butuh *system call*, dan perpindahan antar-thread (*context switch*) dilakukan oleh kernel. Karena itu selama hampir dua dekade praktik standarnya adalah memakai **thread pool**. *Virtual thread* di Java 21 mengubah aturan main ini, seperti yang akan kita lihat nanti.

Semua contoh di bawah memakai helper `Sim.java` yang mensimulasikan service dengan `Thread.sleep`. Log-nya juga mencetak nama thread, supaya terlihat tugas mana berjalan di thread mana.

### 6.1 `Thread`: Fondasi Paling Dasar

```java
// code/java/core/PlatformThreadExample.java
var book = new AtomicReference<Sim.Book>();
var stock = new AtomicReference<Sim.Stock>();
var reviews = new AtomicReference<List<Sim.Review>>();
var promo = new AtomicReference<Sim.Promo>();
var error = new AtomicReference<Throwable>();

Thread.UncaughtExceptionHandler onError = (t, e) -> error.compareAndSet(null, e);

Thread[] threads = {
    new Thread(() -> book.set(Sim.getBook("B-001")), "t-book"),
    new Thread(() -> stock.set(Sim.getStock("B-001")), "t-stock"),
    new Thread(() -> reviews.set(Sim.getReviews("B-001")), "t-review"),
    // Java 21+: builder API untuk platform thread
    Thread.ofPlatform().name("t-promo").unstarted(() -> promo.set(Sim.getPromo("B-001"))),
};

for (Thread t : threads) {
    t.setUncaughtExceptionHandler(onError);
    t.start();
}
for (Thread t : threads) {
    t.join(); // happens-before: semua tulisan di thread t terlihat setelah join()
}
```

```
[+    0ms] t-book             book-service    mulai
[+    0ms] t-stock            stock-service   mulai
[+    0ms] t-promo            promo-service   mulai
[+    0ms] t-review           review-service  mulai
[+  206ms] t-stock            stock-service   selesai (200ms)
[+  255ms] t-promo            promo-service   selesai (250ms)
[+  304ms] t-book             book-service    selesai (300ms)
[+  405ms] t-review           review-service  selesai (400ms)

Total : 455ms
```

Kode ini bekerja, tetapi lihat berapa banyak "upacara" yang harus kita tulis sendiri: wadah hasil (`AtomicReference`), penangkap error (`UncaughtExceptionHandler`), dan `join()` satu per satu. `Runnable` tidak bisa mengembalikan nilai, jadi hasilnya harus "diselundupkan" lewat variabel bersama. Total 455 ms (sedikit di atas 400 ms) juga memperlihatkan biaya membuat thread OS baru di setiap request.

**Fungsi:** unit eksekusi paling dasar di JVM.

**Kelebihan:**
- Kontrol penuh: nama, prioritas, *daemon*, *uncaught exception handler*.
- Tersedia di semua versi Java, tanpa abstraksi tambahan.
- Bagus untuk memahami konsep dasar (`start`, `join`, *happens-before*).

**Keterbatasan:**
- Mahal dibuat dan dihancurkan, jadi tidak cocok untuk satu thread per request di produksi.
- Tidak ada nilai kembali, propagasi error, maupun pembatalan yang rapi.

### 6.2 `ExecutorService` + `Future`: Thread Pool yang Dikelola JDK

`ExecutorService` memisahkan **apa yang dikerjakan** (task) dari **bagaimana menjalankannya** (thread pool). Thread dipakai ulang, task bisa mengembalikan nilai lewat `Callable`, dan hasilnya diambil melalui `Future`.

```java
// code/java/core/ExecutorServiceExample.java
// ExecutorService implements AutoCloseable sejak Java 19:
// close() menunggu semua task selesai lalu mematikan pool.
try (ExecutorService pool = Executors.newFixedThreadPool(4)) {

    Future<Sim.Book> book = pool.submit(() -> Sim.getBook("B-001"));
    Future<Sim.Stock> stock = pool.submit(() -> Sim.getStock("B-001"));
    Future<List<Sim.Review>> reviews = pool.submit(() -> Sim.getReviews("B-001"));
    Future<Sim.Promo> promo = pool.submit(() -> Sim.getPromo("B-001"));

    // get() memblok sampai hasil tersedia; total ≈ task paling lambat.
    var detail = new Sim.BookDetail(book.get(), stock.get(), reviews.get(), promo.get());

    // Timeout + pembatalan
    Future<List<Sim.Review>> slow = pool.submit(() -> Sim.getReviews("B-001"));
    try {
        slow.get(250, TimeUnit.MILLISECONDS);
    } catch (TimeoutException e) {
        slow.cancel(true); // true = interrupt thread yang sedang mengerjakan
    }
}
```

```
=== submit() + Future.get() ===
[+    0ms] pool-1-thread-1    book-service    mulai
[+    0ms] pool-1-thread-2    stock-service   mulai
[+    0ms] pool-1-thread-3    review-service  mulai
[+    0ms] pool-1-thread-4    promo-service   mulai
...
[+  405ms] pool-1-thread-3    review-service  selesai (400ms)
Total : 408ms

=== Future.get(timeout) + cancel() ===
[+    0ms] pool-1-thread-2    review-service  mulai
Timeout 250ms → review dibatalkan, tampilkan halaman tanpa review
[+  252ms] pool-1-thread-2    review-service  DIBATALKAN (interrupted)
Total : 253ms

=== Error dibungkus ExecutionException ===
[+  153ms] pool-1-thread-4    promo-service   GAGAL: 503 service unavailable
Penyebab: promo-service: 503 service unavailable
```

Mekanisme pembatalan di Java bekerja melalui **interrupt**: `cancel(true)` menyetel flag interrupt pada thread pekerja, dan operasi blocking seperti `Thread.sleep`, `Object.wait`, atau I/O yang *interruptible* akan melempar `InterruptedException`. Sama seperti `context` di Go, sifatnya kooperatif. Kode yang menelan `InterruptedException` tanpa mengembalikan status interrupt (`Thread.currentThread().interrupt()`) akan merusak mekanisme ini.

Ukuran pool menjadi keputusan desain. Rumus Goetz di bagian 3.6 bisa dipakai sebagai titik awal. Untuk I/O-bound, ukuran pool yang terlalu kecil membuat task mengantri; untuk CPU-bound, pool yang lebih besar dari jumlah core hanya menambah *context switch*.

**Fungsi:** menjalankan task di thread pool yang dipakai ulang, dengan nilai kembali dan pembatalan.

**Kelebihan:**
- Thread dipakai ulang, sehingga overhead pembuatan thread hilang.
- `Callable` + `Future` memberi nilai kembali, error (`ExecutionException`), timeout, dan `cancel`.
- Ukuran pool bisa disesuaikan dengan beban (fixed, cached, scheduled, work-stealing).

**Keterbatasan:**
- `Future.get()` bersifat blocking, dan tidak ada cara deklaratif untuk menggabungkan atau merangkai beberapa Future.
- Ukuran pool harus di-*tuning*. Pool penuh berarti task mengantri.

### 6.3 `CompletableFuture`: Komposisi Asynchronous

`CompletableFuture` (Java 8) adalah `Future` yang bisa **dirangkai**: hasil satu tahap mengalir ke tahap berikutnya tanpa kita harus memblok di tengah jalan. Konsepnya sangat mirip `Promise` di JavaScript. Di sini kita sekaligus memodelkan dependensi `book → author` dan fallback ketika promo gagal.

```java
// code/java/core/CompletableFutureExample.java
// Selalu berikan executor sendiri untuk I/O. Tanpa argumen executor,
// supplyAsync memakai ForkJoinPool.commonPool() yang ukurannya ≈ jumlah core.
try (ExecutorService io = Executors.newFixedThreadPool(8)) {

    var book = CompletableFuture.supplyAsync(() -> Sim.getBook("B-001"), io);

    // author BERGANTUNG pada book (butuh authorId) → thenCompose.
    // Critical path: book (300ms) → author (150ms) = 450ms.
    var author = book.thenCompose(b ->
            CompletableFuture.supplyAsync(() -> Sim.getAuthor(b.authorId()), io));

    var stock = CompletableFuture.supplyAsync(() -> Sim.getStock("B-001"), io);
    var reviews = CompletableFuture.supplyAsync(() -> Sim.getReviews("B-001"), io);

    // Promo gagal → jangan gagalkan seluruh halaman, cukup fallback ke null.
    var promo = CompletableFuture.supplyAsync(() -> Sim.getPromoBroken("B-001"), io)
            .exceptionally(ex -> null);

    Page page = CompletableFuture.allOf(book, author, stock, reviews, promo)
            .thenApply(v -> new Page(
                    new Sim.BookDetail(book.join(), stock.join(), reviews.join(), promo.join()),
                    author.join()))
            .join();
}
```

```
=== allOf + thenCompose (dependensi) + fallback ===
[+    1ms] pool-1-thread-1    book-service    mulai
[+    2ms] pool-1-thread-2    stock-service   mulai
[+    2ms] pool-1-thread-3    review-service  mulai
[+    2ms] pool-1-thread-4    promo-service   mulai
[+  158ms] pool-1-thread-4    promo-service   GAGAL: 503 service unavailable
[+  159ms] pool-1-thread-4    promo-service   fallback: tanpa promo (...)
[+  210ms] pool-1-thread-2    stock-service   selesai (200ms)
[+  308ms] pool-1-thread-1    book-service    selesai (300ms)
[+  310ms] pool-1-thread-5    author-service  mulai
[+  409ms] pool-1-thread-3    review-service  selesai (400ms)
[+  461ms] pool-1-thread-5    author-service  selesai (150ms)
Hasil : "Belajar Concurrency" | stok=17 | review=2 | promo=tidak ada | penulis=Ratna Sari
Total : 470ms (critical path 450ms)
```

Log di atas adalah ilustrasi critical path dari bagian 1.3. `author-service` mulai tepat di +310 ms, begitu `book` selesai, tanpa menunggu `review`. Totalnya 470 ms, yaitu panjang critical path (450 ms) ditambah overhead. Promo yang gagal tidak menggagalkan halaman karena `exceptionally` mengubah error menjadi nilai default.

Operator yang paling sering dipakai:

| Operator               | Kegunaan                                              |
| ---------------------- | ----------------------------------------------------- |
| `thenApply`            | Transformasi hasil (seperti `map`)                    |
| `thenCompose`          | Rangkai ke async berikutnya (seperti `flatMap`)       |
| `thenCombine`          | Gabungkan dua future independen                       |
| `allOf` / `anyOf`      | Tunggu semua / tunggu salah satu                      |
| `exceptionally` / `handle` | Fallback atau tangani error                       |
| `orTimeout` / `completeOnTimeout` | Gagal atau isi nilai default jika melewati batas waktu (Java 9+) |

Ada satu jebakan yang perlu diketahui: `completeOnTimeout` dan `cancel()` pada `CompletableFuture` **tidak menghentikan task yang sedang berjalan**. Future-nya selesai dengan nilai default, tetapi thread di belakangnya tetap bekerja sampai tuntas. Log contoh kedua memperlihatkannya: review sudah "dipotong" di 250 ms, tetapi baris `review-service selesai` tetap muncul di +402 ms.

**Fungsi:** menyusun alur kerja asynchronous secara deklaratif: rantai, gabungan, fallback, dan timeout.

**Kelebihan:**
- Ekspresif untuk graf dependensi yang kompleks (`thenCompose`, `thenCombine`, `allOf`).
- Penanganan error menjadi bagian dari alur (`exceptionally`, `handle`).
- Non-blocking: thread tidak harus menunggu di setiap tahap.
- Menjadi tipe kembalian standar untuk `@Async` di Spring dan banyak library klien.

**Keterbatasan:**
- Kode bergaya callback sulit dibaca jika rantainya panjang, dan *stack trace* error-nya terpotong-potong.
- Tanpa executor eksplisit, task jatuh ke `ForkJoinPool.commonPool()` yang kecil. Ini jebakan klasik untuk I/O.
- `cancel()` tidak meng-*interrupt* task yang sedang berjalan.

### 6.4 Virtual Thread (Java 21+): Thread Murah untuk I/O

**Virtual thread** (JEP 444) adalah jawaban Java atas goroutine. Virtual thread adalah objek `Thread` biasa (API-nya sama), tetapi dijadwalkan oleh JVM di atas sekumpulan kecil **carrier thread** (sebuah `ForkJoinPool` berukuran ≈ jumlah core). Ketika virtual thread memanggil operasi blocking seperti `Thread.sleep`, membaca socket, atau query JDBC, JVM menyimpan *stack*-nya ke heap (*unmount*) dan carrier thread langsung dipakai virtual thread lain. Saat I/O selesai, virtual thread di-*mount* kembali, bisa di carrier yang berbeda.

Akibatnya, kita bisa kembali menulis kode **blocking yang sederhana** tanpa kehilangan skalabilitas.

```java
// code/java/core/VirtualThreadExample.java
// Satu virtual thread baru untuk SETIAP task. Tidak perlu pooling.
try (ExecutorService vt = Executors.newVirtualThreadPerTaskExecutor()) {
    Future<Sim.Book> book = vt.submit(() -> Sim.getBook("B-001"));
    Future<Sim.Stock> stock = vt.submit(() -> Sim.getStock("B-001"));
    Future<List<Sim.Review>> reviews = vt.submit(() -> Sim.getReviews("B-001"));
    Future<Sim.Promo> promo = vt.submit(() -> Sim.getPromo("B-001"));

    var detail = new Sim.BookDetail(book.get(), stock.get(), reviews.get(), promo.get());
}

// Skala: 100.000 task blocking @1 detik
try (ExecutorService vt = Executors.newVirtualThreadPerTaskExecutor()) {
    IntStream.range(0, 100_000).forEach(i -> vt.submit(() -> {
        Thread.sleep(Duration.ofSeconds(1)); // anggap saja HTTP call 1 detik
        return i;
    }));
}
```

```
=== Agregasi detail buku dengan virtual thread ===
[+    3ms] virtual#32         stock-service   mulai
[+    4ms] virtual#36         promo-service   mulai
[+    4ms] virtual#30         book-service    mulai
[+    4ms] virtual#34         review-service  mulai
...
Total : 418ms

=== Skala: 100.000 task blocking @1 detik ===
100.000 virtual thread selesai dalam 1350ms
(Dengan fixed pool 200 platform thread, ini butuh ±500 detik)

=== Membuat virtual thread secara langsung ===
Halo dari VirtualThread[#100044,vt-manual]/runnable@ForkJoinPool-1-worker-3
```

Seratus ribu tugas yang masing-masing menunggu 1 detik selesai dalam **1,35 detik**. Dengan pool 200 platform thread, pekerjaan yang sama butuh `100.000 / 200 × 1 detik = 500 detik`. Baris terakhir memperlihatkan anatominya: `VirtualThread[#100044]` sedang menumpang di `ForkJoinPool-1-worker-3`, salah satu carrier thread.

Beberapa hal yang perlu diperhatikan:

- **Jangan mem-*pool* virtual thread.** Virtual thread dibuat untuk sekali pakai. Gunakan `newVirtualThreadPerTaskExecutor()` atau `Thread.ofVirtual()`.
- **Pool tidak lagi menjadi pembatas concurrency.** Dulu ukuran thread pool secara tidak langsung melindungi database. Sekarang kita harus membatasinya secara eksplisit, misalnya dengan `Semaphore` atau ukuran *connection pool*.
- **Tidak mempercepat CPU-bound.** Jumlah carrier sama dengan jumlah core. Virtual thread menolong saat menunggu, bukan saat menghitung.
- **Pinning.** Pada Java 21–23, virtual thread yang memblok di dalam blok `synchronized` akan "menempel" (*pinned*) di carrier-nya. Masalah ini diperbaiki di **Java 24** (JEP 491). Pemanggilan *native* (JNI) masih bisa menyebabkan pinning.
- **Hati-hati dengan `ThreadLocal` yang berat.** Dengan jutaan thread, cache per-thread yang besar bisa memakan memori. Alternatif jangka panjangnya adalah *Scoped Values*.

**Fungsi:** thread ringan yang membuat kode blocking tetap skalabel untuk I/O-bound.

**Kelebihan:**
- Kode tetap sederhana dan imperatif (bisa *debug* dan *profiling* seperti biasa), tanpa callback.
- Bisa jutaan thread, dan tidak perlu menghitung ukuran pool.
- Kompatibel dengan API lama: JDBC, `HttpClient`, `java.io` langsung mendapat manfaat.

**Keterbatasan:**
- Butuh Java 21+, dan idealnya Java 24+ untuk menghindari pinning `synchronized`.
- Tidak membantu CPU-bound, dan perlu pembatasan concurrency eksplisit ke downstream.

### 6.5 Spring Boot `@Async`

Di aplikasi Spring Boot, cara paling idiomatik menjalankan method secara asynchronous adalah anotasi `@Async`. Spring membungkus bean dengan **proxy**. Ketika method `@Async` dipanggil, proxy menyerahkan eksekusinya ke `Executor` dan langsung mengembalikan `CompletableFuture` ke pemanggil.

Contoh lengkapnya ada di [`code/java/spring-async`](code/java/spring-async/). Pertama, konfigurasi executor:

```java
// AsyncConfig.java
@Configuration
@EnableAsync // tanpa anotasi ini, @Async diabaikan dan method berjalan synchronous
public class AsyncConfig implements AsyncConfigurer {

    @Bean(name = "ioExecutor")
    @ConditionalOnProperty(name = "spring.threads.virtual.enabled", havingValue = "false", matchIfMissing = true)
    public ThreadPoolTaskExecutor platformIoExecutor() {
        var executor = new ThreadPoolTaskExecutor();
        executor.setCorePoolSize(8);
        executor.setMaxPoolSize(32);
        executor.setQueueCapacity(200); // max pool baru dipakai setelah antrian penuh
        executor.setThreadNamePrefix("io-");
        executor.setTaskDecorator(mdcPropagation());
        executor.initialize();
        return executor;
    }

    @Bean(name = "ioExecutor")
    @ConditionalOnProperty(name = "spring.threads.virtual.enabled", havingValue = "true")
    public SimpleAsyncTaskExecutor virtualIoExecutor() {
        var executor = new SimpleAsyncTaskExecutor("vt-io-");
        executor.setVirtualThreads(true);
        executor.setConcurrencyLimit(1_000); // tetap lindungi downstream dari banjir request
        executor.setTaskDecorator(mdcPropagation());
        return executor;
    }

    /** MDC (dan ThreadLocal lain) TIDAK otomatis ikut pindah ke thread @Async. */
    private static TaskDecorator mdcPropagation() {
        return runnable -> {
            Map<String, String> context = MDC.getCopyOfContextMap(); // dibaca di thread pemanggil
            return () -> {
                if (context != null) MDC.setContextMap(context);   // dipasang di thread @Async
                try { runnable.run(); } finally { MDC.clear(); }
            };
        };
    }
}
```

Kemudian klien yang method-nya diberi `@Async`, dan service yang mengorkestrasinya:

```java
// CatalogClient.java
@Component
public class CatalogClient {

    @Async("ioExecutor")
    public CompletableFuture<Book> getBook(String id) {
        simulateIo("book-service", 300);
        return CompletableFuture.completedFuture(new Book(id, "Belajar Concurrency", "A-42"));
    }

    @Async("ioExecutor")
    public CompletableFuture<Promo> getPromo(String id, boolean down) {
        if (down) {
            // Exception di method @Async ber-return CompletableFuture
            // akan membuat future tersebut "completed exceptionally".
            throw new IllegalStateException("promo-service: 503 service unavailable");
        }
        // ...
    }
    // getStock, getReviews serupa
}

// BookDetailService.java
public BookDetail fetchParallel(String id, boolean promoDown) {
    CompletableFuture<Book> book = client.getBook(id);
    CompletableFuture<Stock> stock = client.getStock(id);
    CompletableFuture<List<Review>> reviews = client.getReviews(id);
    CompletableFuture<Promo> promo = client.getPromo(id, promoDown)
            .exceptionally(ex -> null); // graceful degradation

    return CompletableFuture.allOf(book, stock, reviews, promo)
            .orTimeout(2, TimeUnit.SECONDS) // jangan pernah menunggu tanpa batas
            .thenApply(v -> new BookDetail(book.join(), stock.join(), reviews.join(), promo.join()))
            .join();
}
```

Hasil `curl` ke aplikasi yang berjalan:

```
$ curl localhost:8080/books/B-001
{"mode":"parallel","latencyMs":401,"detail":{...,"promo":{"code":"HEMAT10","discount":10}}}

$ curl "localhost:8080/books/B-001?promoDown=true"
{"mode":"parallel","latencyMs":402,"detail":{...,"promo":null}}

$ curl localhost:8080/books/B-001/sequential
{"mode":"sequential","latencyMs":1159,"detail":{...}}
```

Log server memperlihatkan nama thread dan `reqId` dari MDC yang ikut terbawa ke thread `@Async` berkat `TaskDecorator`:

```
17:45:41.181 [io-8          ] [req=00ae1494] CatalogClient      : review-service mulai
17:45:41.181 [io-5          ] [req=00ae1494] CatalogClient      : promo-service mulai
17:45:41.332 [io-5          ] [req=00ae1494] BookDetailService  : promo gagal, lanjut tanpa promo: ...
17:45:41.382 [io-1          ] [req=00ae1494] CatalogClient      : stock-service selesai (200ms)
```

Dengan `spring.threads.virtual.enabled=true`, prefix thread berubah menjadi `vt-io-*` (virtual thread), tanpa satu baris kode bisnis pun yang berubah. Project ini juga punya tiga test yang bisa dijalankan dengan `mvn test`: latency paralel berada di rentang 400–700 ms, latency sequential minimal 1150 ms, dan kegagalan promo menghasilkan `promo = null`.

Jebakan `@Async` yang paling sering ditemui:

1. **Self-invocation.** Memanggil method `@Async` dari class yang sama (`this.getBook()`) melewati proxy, sehingga method berjalan **synchronous** tanpa pesan error apa pun. Letakkan method `@Async` di bean lain, seperti `CatalogClient` di contoh ini.
2. **Method harus `public`**, dan tipe kembaliannya `void`, `Future`, atau `CompletableFuture`.
3. **Semantik `ThreadPoolTaskExecutor` sering disalahpahami.** Thread baru di atas `corePoolSize` **hanya dibuat setelah antrian penuh**. Executor bawaan Spring Boot memakai 8 core thread dan antrian tak terbatas, jadi `maxPoolSize` praktis tidak pernah tercapai. Selalu definisikan executor sendiri untuk beban I/O.
4. **Context tidak ikut pindah.** MDC, `SecurityContext`, dan transaksi `@Transactional` terikat pada thread. Gunakan `TaskDecorator` untuk MDC/tracing, dan ingat bahwa **transaksi database tidak bisa dibagi antar-thread**.
5. **Error di `@Async void` hilang diam-diam** kalau tidak ada `AsyncUncaughtExceptionHandler`. Contoh `ActivityTracker.trackView` di project ini memperlihatkan pola *fire-and-forget* yang benar.

**Fungsi:** menjalankan method bean secara asynchronous melalui proxy dan executor yang dikelola Spring.

**Kelebihan:**
- Deklaratif: cukup satu anotasi, integrasi penuh dengan dependency injection Spring.
- Executor bisa diganti tanpa mengubah kode bisnis, termasuk beralih ke virtual thread lewat satu properti.
- Cocok untuk *fire-and-forget* (audit log, notifikasi, analytics) dan agregasi paralel.

**Keterbatasan:**
- Bergantung pada proxy AOP, dengan jebakan *self-invocation* dan method non-public.
- Propagasi context (MDC, security, transaksi) harus diurus secara eksplisit.
- Konfigurasi executor bawaan tidak cocok untuk beban I/O tinggi.

### 6.6 Bonus: Structured Concurrency (Java 25, *Preview*)

Ketiga pendekatan sebelumnya punya kelemahan yang sama: tidak ada hubungan formal antara task induk dan sub-task-nya. Kalau satu sub-task gagal, sub-task lain tetap berjalan kecuali kita membatalkannya sendiri. **Structured Concurrency** (JEP 505 di Java 25, masih *preview*) memperkenalkan *scope*: sub-task hidup dan mati di dalam satu blok `try`, persis seperti variabel lokal. Idenya sama dengan errgroup di Go.

```java
// code/java/core/StructuredConcurrencyExample.java
// jalankan: java --enable-preview StructuredConcurrencyExample.java
try (var scope = StructuredTaskScope.open()) { // default: semua harus sukses
    Subtask<Sim.Book> book = scope.fork(() -> Sim.getBook(id));
    Subtask<Sim.Stock> stock = scope.fork(() -> Sim.getStock(id));
    Subtask<List<Sim.Review>> reviews = scope.fork(() -> Sim.getReviews(id));
    Subtask<Sim.Promo> promo = scope.fork(() -> promoSource.get(id));

    scope.join(); // melempar FailedException bila ada sub-task yang gagal

    return new Sim.BookDetail(book.get(), stock.get(), reviews.get(), promo.get());
}
```

```
=== promo-service gagal → sub-task lain di-interrupt ===
[+    0ms] virtual#39         book-service    mulai
[+    0ms] virtual#40         stock-service   mulai
[+    0ms] virtual#42         promo-service   mulai
[+    0ms] virtual#41         review-service  mulai
[+  154ms] virtual#42         promo-service   GAGAL: 503 service unavailable
[+  156ms] virtual#39         book-service    DIBATALKAN (interrupted)
[+  156ms] virtual#40         stock-service   DIBATALKAN (interrupted)
[+  157ms] virtual#41         review-service  DIBATALKAN (interrupted)
Error : promo-service: 503 service unavailable
Total : 161ms
```

Setiap `fork` berjalan di virtual thread, dan begitu satu gagal, yang lain di-*interrupt* otomatis. Karena masih preview, API-nya sudah beberapa kali berubah antarversi JDK dan masih mungkin berubah lagi. Pakai untuk eksplorasi, belum untuk kode produksi.

### 6.7 Bonus: Parallel Stream untuk CPU-Bound

Semua teknik di atas ditujukan untuk I/O-bound. Untuk komputasi murni, Java menyediakan **parallel stream** yang berjalan di atas `ForkJoinPool.commonPool()`. Data dipecah (*split*), dikerjakan di beberapa core dengan algoritma *work-stealing*, lalu hasilnya digabung.

```java
// code/java/core/ParallelStreamExample.java
long count = IntStream.range(0, 8_000_000).parallel()
        .filter(ParallelStreamExample::isPrime)
        .count();
```

```
availableProcessors = 8
commonPool parallelism = 7
sequential   prima=539777  waktu=407ms
parallel     prima=539777  waktu=109ms
speedup = 3,73x
```

Hasilnya serupa dengan Go (≈3,7–4,3× di 8 core heterogen). Perhatikan `commonPool parallelism = 7`, yaitu jumlah core dikurangi satu, karena thread pemanggil ikut bekerja. Ukuran sekecil ini adalah alasan mengapa **parallel stream tidak boleh dipakai untuk I/O blocking**: tujuh HTTP call yang lambat sudah cukup untuk melumpuhkan seluruh parallel stream di aplikasi, karena pool-nya dipakai bersama oleh semua kode di JVM.

### 6.8 Ringkasan Java

| Teknik                     | Versi   | Pakai saat…                                           |
| -------------------------- | ------- | ----------------------------------------------------- |
| `Thread`                   | 1.0+    | Belajar konsep, thread *long-running* khusus          |
| `ExecutorService` + `Future` | 5+    | Pool dengan ukuran terkontrol, kode lama              |
| `CompletableFuture`        | 8+      | Graf dependensi, fallback, timeout deklaratif         |
| Virtual Thread             | 21+     | I/O-bound dengan kode blocking yang sederhana         |
| Spring `@Async`            | Spring  | Aplikasi Spring, fire-and-forget, agregasi paralel    |
| Structured Concurrency     | 25 (preview) | Fail-fast dengan pembatalan otomatis (eksperimen) |
| Parallel stream / ForkJoin | 7/8+    | CPU-bound murni                                       |

---
## 7. Paralel Proses di NodeJS (TypeScript)

NodeJS punya model yang berbeda dari Go dan Java. **Kode JavaScript berjalan di satu thread** (*main thread*). Tidak ada dua baris JavaScript yang dieksekusi bersamaan di thread yang sama. Lalu bagaimana NodeJS bisa melayani ribuan koneksi sekaligus? Jawabannya ada di **event loop** dan **libuv**.

![NodeJS Event Loop](assets/06-nodejs-event-loop.gif)

Ketika kode kita memanggil `fetch()` atau query database, NodeJS tidak menunggu. Operasi I/O diserahkan ke bawah:

- **I/O jaringan** (HTTP, TCP, database driver) ditangani langsung oleh mekanisme non-blocking OS (`epoll`, `kqueue`, IOCP).
- **Operasi yang tidak punya versi non-blocking** di level OS, seperti sebagian besar operasi file system, `dns.lookup`, `crypto.pbkdf2`, dan `zlib`, dijalankan di **thread pool libuv** (default 4 thread, bisa diubah lewat `UV_THREADPOOL_SIZE`).

Main thread hanya **memulai** I/O dan **menjalankan callback** ketika hasilnya siap. Di antara keduanya, event loop bebas melayani hal lain. Itulah sebabnya NodeJS sangat efisien untuk I/O-bound. Di sisi lain, NodeJS sangat rentan terhadap CPU-bound, seperti yang akan kita lihat di bagian 7.5.

Satu konsep penting sebelum masuk ke kode: **Promise bersifat *eager*.** Operasi asynchronous dimulai saat fungsinya **dipanggil**, bukan saat di-`await`. `await` hanya berarti "tunggu hasilnya di sini". Karena itu kode berikut tetap sequential:

```ts
// code/nodejs/src/00-sequential.ts — total ±1157ms
const book = await getBook('B-001');
const stock = await getStock('B-001');     // baru dimulai setelah book selesai
const reviews = await getReviews('B-001'); // baru dimulai setelah stock selesai
const promo = await getPromo('B-001');
```

Ini salah satu sumber latency paling umum di codebase NodeJS: `await` berurutan untuk operasi yang sebenarnya independen.

Semua contoh di folder `code/nodejs` bisa dijalankan langsung dengan `node src/<file>.ts` di Node 22.18+ atau 24+, karena Node sudah bisa membuang anotasi tipe TypeScript (*type stripping*) tanpa build step.

### 7.1 `Promise.all`: Semua Harus Sukses

`Promise.all` menerima array promise dan menghasilkan satu promise yang *fulfilled* ketika **semua** sukses, atau *rejected* begitu **salah satu** gagal (*fail-fast*).

```ts
// code/nodejs/src/01-promise-all.ts
// Promise dibuat (dan I/O dimulai) saat fungsi dipanggil, BUKAN saat di-await.
const [book, stock, reviews, promo] = await Promise.all([
  getBook('B-001'),
  getStock('B-001'),
  getReviews('B-001'),
  getPromo('B-001'),
]);
```

```
=== Promise.all: semua sukses ===
[+    0ms] thread#0 book-service     mulai
[+    0ms] thread#0 stock-service    mulai
[+    0ms] thread#0 review-service   mulai
[+    0ms] thread#0 promo-service    mulai
[+  201ms] thread#0 stock-service    selesai (200ms)
[+  252ms] thread#0 promo-service    selesai (250ms)
[+  301ms] thread#0 book-service     selesai (300ms)
[+  401ms] thread#0 review-service   selesai (400ms)
Total : 404ms
```

Perhatikan `thread#0` di semua baris. Semuanya berjalan di satu thread yang sama, tetapi waktunya tetap tumpang-tindih. Ini concurrency tanpa parallelism, persis seperti animasi I/O-bound di bagian 2.1.

Untuk dependensi (author butuh `authorId` dari book), cukup bungkus rantai kecil yang sequential sebagai satu elemen `Promise.all`:

```ts
const [bookWithAuthor, stock2] = await Promise.all([
  // rantai kecil yang sequential DI DALAM cabang paralel
  (async () => {
    const b = await getBook('B-001');
    const a = await getAuthor(b.authorId);
    return { ...b, author: a.name };
  })(),
  getStock('B-001'),
]);
// Total : 451ms (critical path 300 + 150)
```

Sekarang bagian yang sering terlewat. Ketika satu promise gagal, `Promise.all` memang langsung *reject*, **tetapi promise lain tetap berjalan**. JavaScript tidak punya mekanisme pembatalan otomatis untuk promise:

```
=== Promise.all: promo gagal TANPA AbortController ===
[+    0ms] thread#0 book-service     mulai
[+    0ms] thread#0 review-service   mulai
[+    0ms] thread#0 promo-service    mulai
[+  151ms] thread#0 promo-service    GAGAL: 503 service unavailable
Error : promo-service: 503 service unavailable @152ms
        ...perhatikan: book & review tetap selesai di belakang layar (sia-sia)
[+  301ms] thread#0 book-service     selesai (300ms)
[+  401ms] thread#0 review-service   selesai (400ms)
```

Solusinya adalah **`AbortController`**, mekanisme pembatalan standar yang didukung `fetch`, `node:timers/promises`, sebagian besar driver database modern, dan banyak SDK. Ini setara dengan `context` di Go:

```ts
const controller = new AbortController();
const { signal } = controller;

// helper: bila satu task gagal, batalkan yang lain
const cancelOnError = <T>(p: Promise<T>): Promise<T> =>
  p.catch((err) => {
    controller.abort(err);
    throw err;
  });

await Promise.all([
  cancelOnError(getBook('B-001', signal)),
  cancelOnError(getReviews('B-001', signal)),
  cancelOnError(getPromoBroken('B-001', signal)),
]);
```

```
=== Promise.all: promo gagal DENGAN AbortController ===
[+  151ms] thread#0 promo-service    GAGAL: 503 service unavailable
Error : promo-service: 503 service unavailable @155ms
[+  157ms] thread#0 book-service     DIBATALKAN (abort)
[+  157ms] thread#0 review-service   DIBATALKAN (abort)
```

**Fungsi:** menjalankan beberapa promise bersamaan dan menunggu semuanya sukses.

**Kelebihan:**
- Paling ringkas dan paling umum dipakai. Hasilnya berurutan sesuai input dan bertipe kuat di TypeScript (tuple).
- *Fail-fast*: error langsung terlihat tanpa menunggu yang lain.

**Keterbatasan:**
- Tidak membatalkan promise lain. Butuh `AbortController` secara eksplisit.
- Tidak membatasi jumlah concurrency. `Promise.all(10_000 items)` menembak 10.000 request sekaligus.

### 7.2 `Promise.allSettled`: Hasil Parsial

`Promise.allSettled` (ES2020) **tidak pernah reject**. Ia menunggu semua promise selesai, baik sukses maupun gagal, lalu mengembalikan status masing-masing. Ini alat utama untuk *graceful degradation*.

```ts
// code/nodejs/src/02-promise-allsettled.ts
const [book, stock, reviews, promo] = await Promise.allSettled([
  getBook('B-001'),
  getStock('B-001'),
  getReviews('B-001'),
  getPromoBroken('B-001'),
]);

// Data wajib: book & stock. Data opsional: reviews & promo.
if (book.status === 'rejected' || stock.status === 'rejected') {
  throw new Error('data wajib gagal dimuat');
}

const detail = {
  book: book.value,
  stock: stock.value,
  reviews: reviews.status === 'fulfilled' ? reviews.value : [],
  promo: promo.status === 'fulfilled' ? promo.value : null,
};
```

```
  book     → fulfilled
  stock    → fulfilled
  reviews  → fulfilled
  promo    → rejected (promo-service: 503 service unavailable)

Hasil : "Belajar Concurrency" | stok=17 | review=2 | promo=tidak ada
Total : 402ms (menunggu yang paling lambat)
```

Pola "data wajib vs data opsional" di atas patut dijadikan kebiasaan. Tidak semua data dalam satu halaman sama pentingnya. Gagal memuat promo seharusnya tidak membuat pengguna melihat halaman error.

**Fungsi:** menunggu semua promise selesai dan mendapatkan status masing-masing.

**Kelebihan:**
- Tidak ada error yang "hilang". Setiap kegagalan bisa dicatat dan ditangani satu per satu.
- Ideal untuk agregasi dengan data opsional dan untuk *batch job* yang tidak boleh berhenti di tengah.

**Keterbatasan:**
- Selalu menunggu yang **paling lambat**, termasuk yang sudah pasti gagal. Kombinasikan dengan timeout.
- Kode pemrosesan hasilnya lebih panjang (cek `status` satu per satu).

### 7.3 `Promise.race` dan `Promise.any`: Ambil yang Pertama

Dua kombinator ini sama-sama mengambil hasil **pertama**, tetapi dengan aturan berbeda:

- **`Promise.race`**: pemenangnya adalah promise pertama yang *settle*, entah sukses atau gagal. Pola klasiknya adalah **timeout**.
- **`Promise.any`** (ES2021): pemenangnya adalah promise pertama yang **sukses**. Yang gagal diabaikan, kecuali kalau semuanya gagal (hasilnya `AggregateError`). Pola klasiknya adalah **hedged request**: kirim request yang sama ke beberapa replika, lalu ambil yang tercepat.

```ts
// code/nodejs/src/03-promise-race-any.ts

// 1. Promise.race sebagai timeout
const timeout = (ms: number) =>
  new Promise<never>((_, reject) => setTimeout(() => reject(new Error(`timeout ${ms}ms`)), ms));
await Promise.race([getReviews('B-001'), timeout(250)]);

// 2. Cara modern: AbortSignal.timeout → I/O benar-benar dihentikan
await getReviews('B-001', AbortSignal.timeout(250));

// 3. Promise.any: hedged request ke beberapa replika
const ctrl = new AbortController();
const winner = await Promise.any([
  fetchFromMirror('mirror-jakarta', 90, false, ctrl.signal),   // paling cepat, tapi gagal
  fetchFromMirror('mirror-singapore', 140, true, ctrl.signal), // sukses pertama → pemenang
  fetchFromMirror('mirror-tokyo', 320, true, ctrl.signal),
]);
ctrl.abort(); // hentikan request yang kalah agar tidak membuang resource
```

```
=== Promise.race: timeout 250ms untuk review (400ms) ===
[+    0ms] thread#0 review-service   mulai
Error : timeout 250ms @251ms
        (getReviews tetap berjalan sampai selesai karena tidak dibatalkan)
[+  401ms] thread#0 review-service   selesai (400ms)

=== AbortSignal.timeout(250): timeout + pembatalan ===
[+    2ms] thread#0 review-service   mulai
[+  252ms] thread#0 review-service   DIBATALKAN (abort)
Error : AbortError @252ms

=== Promise.any: ambil replika tercepat yang sukses ===
[+   91ms] thread#0 mirror-jakarta   GAGAL
[+  141ms] thread#0 mirror-singapore sukses (140ms)
Pemenang : mirror-singapore @141ms
Semua gagal → AggregateError: [ 'a', 'b' ]
```

Bandingkan dua output timeout di atas. `Promise.race` hanya **berhenti menunggu**, sementara operasi di belakangnya tetap jalan (pola yang sama dengan `completeOnTimeout` di Java). `AbortSignal.timeout` benar-benar **menghentikan** operasinya. Untuk kode produksi, pilih yang kedua. Jika perlu menggabungkan sinyal timeout dengan sinyal pembatalan dari request, gunakan `AbortSignal.any([signalA, signalB])`.

**Fungsi:** mengambil hasil pertama, untuk timeout (`race`) atau hasil sukses tercepat (`any`).

**Kelebihan:**
- `race` memberi batas waktu pada operasi apa pun, bahkan yang tidak mendukung `AbortSignal`.
- `any` memangkas *tail latency* lewat redundansi (hedging) dan *failover* otomatis.

**Keterbatasan:**
- Tidak ada yang membatalkan "pihak yang kalah" secara otomatis. Selalu pasangkan dengan `AbortController`.
- Hedging melipatgandakan beban ke downstream, jadi pakai dengan bijak (misalnya kirim request kedua hanya jika yang pertama belum kembali setelah p95).

### 7.4 Membatasi Concurrency

`Promise.all(items.map(fn))` adalah pola yang sangat umum, sekaligus berbahaya untuk data besar. Kalau `items` berisi 10.000 elemen, 10.000 request langsung ditembakkan ke database atau API. NodeJS sendiri tidak keberatan (promise itu murah), tetapi *connection pool* habis, rate limit terlampaui, dan yang paling sering terjadi: database melambat untuk **semua** pengguna.

Pembatasnya bisa ditulis sendiri dalam beberapa baris:

```ts
// code/nodejs/src/04-concurrency-limit.ts
async function mapWithLimit<T, R>(
  items: readonly T[],
  limit: number,
  fn: (item: T, index: number) => Promise<R>,
): Promise<R[]> {
  const results = new Array<R>(items.length);
  let next = 0;

  // `limit` buah "worker" yang masing-masing mengambil item berikutnya.
  // Aman tanpa lock: JavaScript single-threaded, `next++` tidak bisa disela.
  async function worker(): Promise<void> {
    while (next < items.length) {
      const i = next++;
      results[i] = await fn(items[i], i);
    }
  }

  await Promise.all(Array.from({ length: Math.min(limit, items.length) }, worker));
  return results;
}
```

```
=== Tanpa limit: 12 request sekaligus ===
Total : 101ms (cepat, tapi 12 koneksi bersamaan)

=== mapWithLimit(limit = 4) ===
[+    0ms] thread#0 smtp             kirim ke user01@mail.test
[+    0ms] thread#0 smtp             kirim ke user02@mail.test
[+    0ms] thread#0 smtp             kirim ke user03@mail.test
[+    0ms] thread#0 smtp             kirim ke user04@mail.test
[+  102ms] thread#0 smtp             kirim ke user05@mail.test
...
Terkirim: 12 | Total : 305ms (12 / 4 × 100ms)
```

Ini adalah worker pool dari bagian 5.4, versi JavaScript. Komentar soal "aman tanpa lock" menarik untuk diperhatikan. Karena JavaScript single-threaded dan `next++` tidak mengandung `await`, tidak ada worker lain yang bisa menyela di tengah operasi tersebut. Di Go atau Java, kode yang sama butuh `atomic` atau `mutex`.

Untuk proyek nyata, library seperti `p-limit` (fungsi limiter yang dipakai bersama) atau `p-map` (map dengan opsi `concurrency`) menawarkan pola yang sama dengan fitur tambahan.

**Fungsi:** menjalankan banyak operasi async dengan jumlah maksimum yang berjalan bersamaan.

**Kelebihan:**
- Melindungi downstream dan memberi penggunaan resource yang dapat diprediksi.
- Tetap jauh lebih cepat daripada sequential (305 ms vs 1200 ms untuk 12 item).

**Keterbatasan:**
- Butuh kode tambahan atau dependensi, karena tidak ada di standard library.
- Nilai `limit` harus disesuaikan dengan kapasitas downstream.

### 7.5 `worker_threads`: Paralelisme Sungguhan untuk CPU-Bound

Semua teknik Promise di atas hanya mempercepat **I/O-bound**. Untuk **CPU-bound**, Promise tidak membantu sama sekali, karena komputasinya tetap berjalan di satu-satunya main thread. Lebih buruk lagi, selama komputasi berlangsung **event loop membeku**: tidak ada request lain yang dilayani, tidak ada timer yang berjalan, tidak ada health check yang dijawab.

![NodeJS CPU-bound](assets/07-nodejs-cpu-blocking.gif)

Modul `node:worker_threads` memberi NodeJS thread sungguhan. Setiap worker punya *isolate* V8 dan event loop sendiri, dan berkomunikasi dengan main thread lewat *message passing* (`postMessage`).

```ts
// code/nodejs/src/05-worker-threads.ts
function runInWorker(lo: number, hi: number): Promise<number> {
  return new Promise((resolve, reject) => {
    const worker = new Worker(new URL('./prime-worker.ts', import.meta.url), {
      workerData: { lo, hi },
    });
    worker.once('message', resolve);
    worker.once('error', reject);
  });
}

const workers = availableParallelism();
const chunk = Math.ceil(LIMIT / workers);
const parts = await Promise.all(
  Array.from({ length: workers }, (_, i) =>
    runInWorker(i * chunk, Math.min((i + 1) * chunk, LIMIT))),
);

// code/nodejs/src/prime-worker.ts
const { lo, hi } = workerData as { lo: number; hi: number };
parentPort!.postMessage(countPrimes(lo, hi));
```

Contoh ini memasang *heartbeat* `setInterval` 50 ms untuk mengukur seberapa responsif event loop:

```
=== Main thread (blocking) ===
prima=539777 waktu=753ms heartbeat=1 tick (harusnya ±15)

=== 8 worker thread (paralel) ===
prima=539777 waktu=245ms heartbeat=4 tick (event loop tetap responsif)
speedup=3.07x
```

Di main thread, heartbeat yang seharusnya berdetak 15 kali hanya berdetak sekali, karena event loop terblokir selama 753 ms. Di server produksi, artinya semua request lain ikut tertahan selama itu. Dengan worker thread, komputasinya 3× lebih cepat dan, yang lebih penting, **event loop tetap bebas**. Speedup-nya sedikit lebih rendah dibanding Go dan Java karena ada biaya membuat worker (setiap worker memuat isolate V8 dan modulnya sendiri). Di produksi, worker sebaiknya dibuat sekali lalu dipakai ulang lewat pool, misalnya dengan library Piscina.

Opsi lain untuk paralelisme di NodeJS adalah **multi-proses**: modul `cluster` atau `child_process`, atau menjalankan beberapa instance di belakang load balancer (PM2, replika Kubernetes). Pendekatan ini meningkatkan *throughput* keseluruhan, tetapi tidak mempercepat satu komputasi berat dalam satu request.

**Fungsi:** menjalankan JavaScript di thread terpisah untuk komputasi berat.

**Kelebihan:**
- Paralelisme sungguhan di banyak core.
- Event loop tetap responsif, sehingga server tetap melayani request lain.
- Mendukung `SharedArrayBuffer` dan `Atomics` untuk berbagi memori jika diperlukan.

**Keterbatasan:**
- Biaya startup dan memori per worker cukup besar, jadi gunakan pool.
- Data dikirim dengan *structured clone* (disalin), kecuali dipindahkan (*transfer*) atau dibagi lewat `SharedArrayBuffer`.
- Tidak berguna untuk I/O-bound, karena event loop sudah menanganinya dengan baik.

### 7.6 Ringkasan NodeJS

| Teknik                 | Pakai saat…                                     | Batal otomatis?            |
| ---------------------- | ----------------------------------------------- | -------------------------- |
| `Promise.all`          | Semua data wajib, gagal satu → gagal semua      | Tidak, pakai `AbortController` |
| `Promise.allSettled`   | Ada data opsional, butuh hasil parsial          | Tidak relevan              |
| `Promise.race`         | Timeout pada operasi apa pun                    | Tidak, pakai `AbortSignal.timeout` |
| `Promise.any`          | Hedged request, failover ke replika             | Tidak, abort yang kalah    |
| Concurrency limit      | Ribuan item, downstream terbatas                | Manual                     |
| `worker_threads`       | CPU-bound tanpa membekukan event loop           | `worker.terminate()`       |

---

## 8. Perbandingan Go, Java, dan NodeJS

| Aspek                        | Go                                   | Java (21+)                                      | NodeJS                                    |
| ---------------------------- | ------------------------------------ | ----------------------------------------------- | ----------------------------------------- |
| Unit concurrency             | Goroutine                            | Platform thread / virtual thread                | Promise (di 1 thread JS)                  |
| Model penjadwalan            | M:N (G-M-P), *preemptive*            | 1:1 (platform), M:N (virtual)                   | Event loop, kooperatif                    |
| Biaya per unit               | ±2 KB stack awal                     | ±1 MB (platform), beberapa ratus byte–KB (virtual) | Sangat kecil (objek Promise)          |
| Gaya kode I/O                | Blocking, sinkron                    | Blocking (virtual thread) atau callback (CF)    | `async/await`                             |
| Paralelisme CPU              | Otomatis hingga `GOMAXPROCS`         | Thread pool, ForkJoin, parallel stream          | `worker_threads`, multi-proses            |
| Cancellation                 | `context.Context`                    | Interrupt, `Future.cancel`, scope               | `AbortController` / `AbortSignal`         |
| Fail-fast + batal otomatis   | `errgroup`                           | Structured Concurrency (preview)                | Manual (`Promise.all` + abort)            |
| Hasil parsial                | Channel + `select`                   | `exceptionally`, `handle`                       | `Promise.allSettled`                      |
| Bounded concurrency          | `SetLimit`, semaphore, worker pool   | Fixed pool, `Semaphore`                         | Limiter manual, `p-limit`                 |
| Deteksi race                 | `go run -race`                       | JFR, `jcstress`, review                         | Jarang terjadi (single thread), tapi ada *logical race* antar-`await` |

Ketiganya bisa mencapai latency yang sama untuk I/O-bound. Kita sudah melihat ±400 ms di semua bahasa. Perbedaannya terletak pada **ergonomi** dan **keamanan default**. Go membuat concurrency murah dan eksplisit. Java modern dengan virtual thread mengembalikan kesederhanaan kode blocking. NodeJS membuat I/O concurrency menjadi perilaku default, dengan harga mahal untuk CPU-bound.

---

## 9. Jebakan Umum dan *Best Practice*

Paralel proses adalah alat yang tajam. Berikut hal-hal yang paling sering menjadi masalah di produksi.

**1. Data race dan race condition.** Dua unit eksekusi yang menulis ke data yang sama tanpa sinkronisasi menghasilkan bug yang muncul acak dan sulit direproduksi. Prinsip paling aman: setiap task menulis ke lokasinya sendiri (seperti di contoh WaitGroup), atau kirim hasil lewat channel/future. Di Go, jadikan `-race` bagian dari CI. Di NodeJS, waspadai *logical race*: state yang dibaca sebelum `await` bisa sudah berubah setelah `await`.

**2. Concurrency tanpa batas.** Membuat goroutine, virtual thread, atau promise memang murah. Yang tidak murah adalah koneksi database, kuota API, dan memori di service lain. Selalu tentukan batas, dan gunakan Hukum Little untuk memperkirakan angkanya.

**3. Tidak ada timeout.** Paralelisme membuat latency sama dengan **service yang paling lambat**. Kalau satu service macet tanpa timeout, seluruh request ikut macet. Setiap panggilan ke luar harus punya batas waktu (`context.WithTimeout`, `orTimeout`, `AbortSignal.timeout`), dan batas waktu induk harus diturunkan ke anak-anaknya (*deadline propagation*).

**4. Pembatalan tidak dipropagasikan.** Seperti yang kita lihat di `Promise.race` dan `completeOnTimeout`, "berhenti menunggu" tidak sama dengan "berhenti bekerja". Pekerjaan yang terus berjalan setelah hasilnya tidak dibutuhkan hanya memboroskan resource dan menambah beban saat sistem sedang kesulitan.

**5. Fan-out memperbesar *tail latency*.** Ini konsekuensi statistik yang sering diabaikan. Jeff Dean dan Luiz Barroso dalam *The Tail at Scale* (2013) menunjukkan bahwa jika 1% request ke sebuah server lambat, request yang melakukan fan-out ke banyak server jauh lebih mungkin terkena salah satunya:

```
P(minimal satu lambat) = 1 − (0.99)ᴺ
N = 4   →  3,9%
N = 20  → 18,2%
N = 100 → 63,4%
```

Semakin lebar fan-out, semakin penting memantau **p99**, bukan rata-rata. Mitigasinya antara lain timeout yang ketat, hasil parsial untuk data opsional, dan *hedged request* untuk operasi yang idempoten.

**6. Context tidak ikut pindah thread.** Trace ID, MDC, informasi user, dan transaksi database terikat pada thread atau goroutine asalnya. Di Go, teruskan `ctx` secara eksplisit. Di Java, gunakan `TaskDecorator` atau *context propagation* dari library tracing. Ingat juga bahwa **satu transaksi database tidak boleh dipakai bersama-sama oleh beberapa thread**.

**7. Memparalelkan hal yang tidak perlu.** Overhead penjadwalan, alokasi, dan sinkronisasi itu nyata. Memparalelkan dua operasi 1 ms jarang sepadan dengan kompleksitasnya. Operasi yang punya urutan logis (misalnya validasi lalu simpan) atau yang harus atomik juga tidak boleh diparalelkan.

**8. Ukur sebelum dan sesudah.** Gunakan tracing untuk menemukan kandidat (panggilan berurutan yang independen), ukur p50/p95/p99 sebelum perubahan, lalu ukur lagi setelahnya. Perhatikan juga dampaknya ke downstream, karena latency kita yang turun bisa berarti beban puncak mereka naik.

---

## 10. Penutup

Paralel proses pada dasarnya adalah seni **tidak menunggu tanpa alasan**. Dalam artikel ini kita melihat bahwa satu halaman yang tadinya butuh 1150 ms bisa turun menjadi ±400 ms, sekitar 3× lebih cepat, tanpa mengubah satu pun logika bisnis, cukup dengan mengubah cara memanggil.

Pelajaran terpentingnya justru ada sebelum kode ditulis: **kenali dulu jenis bound-nya.**

- Jika pekerjaannya **I/O-bound** (dan sebagian besar backend memang begitu), yang dibutuhkan adalah **concurrency**: goroutine, virtual thread, atau `Promise.all`. Jumlah tugas bersamaan boleh jauh melebihi jumlah core. Batasnya ada pada kapasitas downstream.
- Jika pekerjaannya **CPU-bound**, yang dibutuhkan adalah **parallelism** sungguhan: goroutine sebanyak `GOMAXPROCS`, `ForkJoinPool`/parallel stream, atau `worker_threads`. Percepatannya dibatasi jumlah core dan Hukum Amdahl.
- Jika pekerjaannya **memory-bound** atau **contention-bound**, menambah thread sering kali tidak membantu. Perbaiki pola akses data atau kurangi perebutan sumber daya.

Setelah itu, pilih alat sesuai kebutuhan *failure handling*:

| Kebutuhan                                  | Go                         | Java                                          | NodeJS                              |
| ------------------------------------------ | -------------------------- | --------------------------------------------- | ----------------------------------- |
| Semua wajib sukses, batalkan jika gagal    | `errgroup`                 | Structured Concurrency / `CompletableFuture`  | `Promise.all` + `AbortController`   |
| Boleh parsial                              | Channel + `select`         | `CompletableFuture.exceptionally`             | `Promise.allSettled`                |
| Batas waktu                                | `context.WithTimeout`      | `orTimeout` / `Future.get(timeout)`           | `AbortSignal.timeout`               |
| Banyak item, downstream terbatas           | `SetLimit` / worker pool   | Fixed pool / `Semaphore`                      | Concurrency limiter                 |
| Kode blocking yang sederhana untuk I/O     | Goroutine (default)        | Virtual thread                                | `async/await` (default)             |
| Integrasi framework                        | —                          | Spring `@Async`                               | —                                   |

Terakhir, ingat bahwa setiap paralelisme membawa tanggung jawab: **timeout, pembatalan, pembatasan, dan observabilitas**. Tanpa keempatnya, latency yang lebih rendah hari ini bisa berubah menjadi insiden di hari dengan trafik tertinggi.

Semua kode di artikel ini tersedia di folder [`code/`](code/) dan bisa langsung dijalankan. Cara termudah memahami konsep-konsep di atas adalah menjalankan contohnya, mengubah latency di file `sim`, lalu melihat sendiri bagaimana angka total berubah. Selamat bereksperimen!

---

### Referensi

- Rob Pike, [*Concurrency is not Parallelism*](https://go.dev/blog/waza-talk) (2012)
- Gene Amdahl, *Validity of the single processor approach to achieving large scale computing capabilities* (1967)
- Brian Goetz dkk., *Java Concurrency in Practice* (2006), bab 8: *Sizing thread pools*
- Jeffrey Dean & Luiz André Barroso, [*The Tail at Scale*](https://research.google/pubs/the-tail-at-scale/), Communications of the ACM (2013)
- Go: [`sync.WaitGroup`](https://pkg.go.dev/sync#WaitGroup), [`errgroup`](https://pkg.go.dev/golang.org/x/sync/errgroup), [`semaphore`](https://pkg.go.dev/golang.org/x/sync/semaphore), [Go 1.25 Release Notes](https://go.dev/doc/go1.25)
- Java: [JEP 444: Virtual Threads](https://openjdk.org/jeps/444), [JEP 491: Synchronize Virtual Threads without Pinning](https://openjdk.org/jeps/491), [JEP 505: Structured Concurrency](https://openjdk.org/jeps/505)
- Spring: [Task Execution and Scheduling](https://docs.spring.io/spring-framework/reference/integration/scheduling.html), [Spring Boot Task Execution](https://docs.spring.io/spring-boot/reference/features/task-execution-and-scheduling.html)
- NodeJS: [The Node.js Event Loop](https://nodejs.org/en/learn/asynchronous-work/event-loop-timers-and-nexttick), [Don't Block the Event Loop](https://nodejs.org/en/learn/asynchronous-work/dont-block-the-event-loop), [`worker_threads`](https://nodejs.org/api/worker_threads.html), [Running TypeScript Natively](https://nodejs.org/en/learn/typescript/run-natively)
