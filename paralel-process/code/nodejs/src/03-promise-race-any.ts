// Promise.race & Promise.any: mengambil hasil PERTAMA.
//   race → pemenang pertama yang settle (sukses ATAU gagal)  → pola timeout
//   any  → pemenang pertama yang SUKSES (abaikan yang gagal)  → pola hedged request
//
//   node src/03-promise-race-any.ts
import { setTimeout as sleep } from 'node:timers/promises';
import { getReviews, log, resetClock } from './sim.ts';

// --- 1. Promise.race sebagai timeout -----------------------------------------
console.log('=== Promise.race: timeout 250ms untuk review (400ms) ===');
resetClock();
let t0 = performance.now();

const timeout = (ms: number) =>
  new Promise<never>((_, reject) => setTimeout(() => reject(new Error(`timeout ${ms}ms`)), ms));

try {
  await Promise.race([getReviews('B-001'), timeout(250)]);
} catch (err) {
  console.log(`Error : ${(err as Error).message} @${Math.round(performance.now() - t0)}ms`);
  console.log('        (getReviews tetap berjalan sampai selesai karena tidak dibatalkan)');
}
await sleep(200);

// --- 2. Cara modern: AbortSignal.timeout → I/O benar-benar dihentikan --------
console.log('\n=== AbortSignal.timeout(250): timeout + pembatalan ===');
resetClock();
t0 = performance.now();
try {
  await getReviews('B-001', AbortSignal.timeout(250));
} catch (err) {
  console.log(`Error : ${(err as Error).name} @${Math.round(performance.now() - t0)}ms`);
}

// --- 3. Promise.any: hedged request ke beberapa replika ----------------------
console.log('\n=== Promise.any: ambil replika tercepat yang sukses ===');
resetClock();
t0 = performance.now();

async function fetchFromMirror(name: string, ms: number, ok: boolean, signal: AbortSignal) {
  log(name, 'mulai');
  await sleep(ms, undefined, { signal });
  if (!ok) {
    log(name, 'GAGAL');
    throw new Error(`${name} error`);
  }
  log(name, `sukses (${ms}ms)`);
  return name;
}

const ctrl = new AbortController();
const winner = await Promise.any([
  fetchFromMirror('mirror-jakarta', 90, false, ctrl.signal),   // paling cepat, tapi gagal
  fetchFromMirror('mirror-singapore', 140, true, ctrl.signal), // sukses pertama → pemenang
  fetchFromMirror('mirror-tokyo', 320, true, ctrl.signal),
]);
ctrl.abort(); // hentikan request yang kalah agar tidak membuang resource
console.log(`Pemenang : ${winner} @${Math.round(performance.now() - t0)}ms`);

// Bila SEMUA gagal, Promise.any reject dengan AggregateError.
try {
  await Promise.any([Promise.reject(new Error('a')), Promise.reject(new Error('b'))]);
} catch (err) {
  console.log(`Semua gagal → ${(err as AggregateError).constructor.name}:`,
    (err as AggregateError).errors.map((e: Error) => e.message));
}
