// Membatasi concurrency: Promise.all(items.map(...)) akan menembak SEMUA sekaligus.
// Untuk ribuan item, itu bisa menghabiskan connection pool / kena rate limit.
// mapWithLimit menjalankan maksimal `limit` promise pada satu waktu.
//
//   node src/04-concurrency-limit.ts
import { setTimeout as sleep } from 'node:timers/promises';
import { log, resetClock } from './sim.ts';

/**
 * Seperti Promise.all(items.map(fn)), tetapi paling banyak `limit` berjalan bersamaan.
 * Hasil tetap berurutan sesuai index input.
 */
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

async function sendEmail(to: string): Promise<string> {
  log('smtp', `kirim ke ${to}`);
  await sleep(100);
  return `ok:${to}`;
}

const emails = Array.from({ length: 12 }, (_, i) => `user${String(i + 1).padStart(2, '0')}@mail.test`);

console.log('=== Tanpa limit: 12 request sekaligus ===');
resetClock();
let t0 = performance.now();
await Promise.all(emails.map(sendEmail));
console.log(`Total : ${Math.round(performance.now() - t0)}ms (cepat, tapi 12 koneksi bersamaan)\n`);

console.log('=== mapWithLimit(limit = 4) ===');
resetClock();
t0 = performance.now();
const results = await mapWithLimit(emails, 4, sendEmail);
console.log(`Terkirim: ${results.length} | Total : ${Math.round(performance.now() - t0)}ms (12 / 4 × 100ms)`);
