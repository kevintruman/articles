// worker_threads: paralelisme SUNGGUHAN di NodeJS untuk pekerjaan CPU-bound.
//
// Promise TIDAK membuat komputasi jadi paralel: kode JavaScript tetap berjalan
// di satu thread. Komputasi berat di main thread akan "membekukan" event loop.
// Heartbeat di bawah memperlihatkan efek itu.
//
//   node src/05-worker-threads.ts
import { availableParallelism } from 'node:os';
import { Worker } from 'node:worker_threads';
import { countPrimes } from './primes.ts';

const LIMIT = 8_000_000;

function startHeartbeat(): () => number {
  let ticks = 0;
  const id = setInterval(() => ticks++, 50); // seharusnya berdetak tiap 50ms
  return () => {
    clearInterval(id);
    return ticks;
  };
}

function runInWorker(lo: number, hi: number): Promise<number> {
  return new Promise((resolve, reject) => {
    const worker = new Worker(new URL('./prime-worker.ts', import.meta.url), {
      workerData: { lo, hi },
    });
    worker.once('message', resolve);
    worker.once('error', reject);
  });
}

// --- 1. Di main thread: event loop terblokir ---------------------------------
console.log('=== Main thread (blocking) ===');
let stop = startHeartbeat();
let t0 = performance.now();
const countMain = countPrimes(0, LIMIT);
let ms = Math.round(performance.now() - t0);
await new Promise((r) => setImmediate(r)); // beri kesempatan timer berjalan
console.log(`prima=${countMain} waktu=${ms}ms heartbeat=${stop()} tick (harusnya ±${Math.round(ms / 50)})`);
const baseline = ms;

// --- 2. Dibagi ke beberapa worker thread --------------------------------------
const workers = availableParallelism();
console.log(`\n=== ${workers} worker thread (paralel) ===`);
stop = startHeartbeat();
t0 = performance.now();

const chunk = Math.ceil(LIMIT / workers);
const parts = await Promise.all(
  Array.from({ length: workers }, (_, i) => runInWorker(i * chunk, Math.min((i + 1) * chunk, LIMIT))),
);
ms = Math.round(performance.now() - t0);
const countWorkers = parts.reduce((a, b) => a + b, 0);
console.log(`prima=${countWorkers} waktu=${ms}ms heartbeat=${stop()} tick (event loop tetap responsif)`);
console.log(`speedup=${(baseline / ms).toFixed(2)}x`);
