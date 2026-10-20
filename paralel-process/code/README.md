# Kode Contoh — Paralel Proses pada Go, Java, dan NodeJS

Semua contoh memakai skenario yang sama: **halaman detail buku** yang memanggil empat service.

| Service          | Latency simulasi |
| ---------------- | ---------------- |
| `book-service`   | 300 ms           |
| `stock-service`  | 200 ms           |
| `review-service` | 400 ms           |
| `promo-service`  | 250 ms (varian gagal: 503 setelah 150 ms) |
| `author-service` | 150 ms (bergantung pada hasil `book-service`) |

Kalau dijalankan berurutan totalnya ±1150 ms. Kalau dijalankan paralel totalnya ±400 ms.

```
code/
├── go/                 Go 1.25+
├── java/
│   ├── core/           Java 21+ (Structured Concurrency butuh Java 25 + --enable-preview)
│   └── spring-async/   Spring Boot 3.5 + Maven, Java 21+
└── nodejs/             Node 22.18+ / 24+ (TypeScript langsung dijalankan Node)
```

---

## Go

```bash
cd go
go mod download

go run ./00-sequential      # baseline ±1150ms
go run ./01-waitgroup       # sync.WaitGroup klasik + WaitGroup.Go (Go 1.25)
go run ./02-errgroup        # errgroup: error pertama + cancel + SetLimit
go run ./03-channel-fanin   # channel fan-out/fan-in + deadline (hasil parsial)
go run ./04-worker-pool     # worker pool & semaphore
go run ./05-cpu-bound       # CPU-bound: speedup dibatasi jumlah core

go run -race ./01-waitgroup # deteksi data race
go vet ./...
```

## Java (core)

Java 22+ bisa langsung menjalankan file sumber yang bergantung pada file lain di folder yang sama (`Sim.java`):

```bash
cd java/core
java SequentialExample.java
java PlatformThreadExample.java
java ExecutorServiceExample.java
java CompletableFutureExample.java
java VirtualThreadExample.java
java ParallelStreamExample.java

# Java 25 (fitur preview)
java --enable-preview StructuredConcurrencyExample.java
```

Untuk Java 21, compile dulu (tanpa contoh Structured Concurrency):

```bash
cd java/core
javac -d out $(ls *.java | grep -v Structured)
java -cp out VirtualThreadExample
```

## Java (Spring Boot `@Async`)

```bash
cd java/spring-async
mvn test                                  # 3 test: paralel ±400ms, sequential ≥1150ms, fallback promo
mvn spring-boot:run                       # mode platform thread (ThreadPoolTaskExecutor)
mvn spring-boot:run -Dspring-boot.run.arguments=--spring.threads.virtual.enabled=true   # mode virtual thread

curl localhost:8080/books/B-001
curl "localhost:8080/books/B-001?promoDown=true"
curl localhost:8080/books/B-001/sequential
```

## NodeJS (TypeScript)

Node 22.18+ / 23.6+ bisa menjalankan file `.ts` secara langsung (*type stripping*), tanpa build step.

```bash
cd nodejs
npm install            # hanya untuk typecheck (typescript + @types/node)

npm run sequential     # baseline ±1150ms
npm run promise-all    # Promise.all + dependensi + AbortController
npm run all-settled    # Promise.allSettled (graceful degradation)
npm run race-any       # Promise.race (timeout), AbortSignal.timeout, Promise.any (hedging)
npm run limit          # membatasi concurrency tanpa library
npm run worker         # worker_threads untuk CPU-bound
npm run all            # jalankan semuanya
npm run typecheck      # tsc --noEmit
```

Untuk Node versi lama, jalankan dengan `npx tsx src/01-promise-all.ts`.

---

Angka latency di output bisa sedikit berbeda (±1–20 ms) tergantung mesin. Angka contoh CPU-bound sangat bergantung pada jumlah dan jenis core.
