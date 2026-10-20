// Promise.all: jalankan bersamaan, tunggu SEMUA sukses (fail-fast bila ada yang gagal).
//
//   node src/01-promise-all.ts
import {
  describe, getAuthor, getBook, getPromo, getPromoBroken, getReviews, getStock, resetClock,
} from './sim.ts';

// --- Skenario 1: semua sukses -------------------------------------------------
console.log('=== Promise.all: semua sukses ===');
resetClock();
let t0 = performance.now();

// Promise dibuat (dan I/O dimulai) saat fungsi dipanggil, BUKAN saat di-await.
const [book, stock, reviews, promo] = await Promise.all([
  getBook('B-001'),
  getStock('B-001'),
  getReviews('B-001'),
  getPromo('B-001'),
]);
console.log('Hasil :', describe({ book, stock, reviews, promo }));
console.log(`Total : ${Math.round(performance.now() - t0)}ms`);

// --- Skenario 2: ada dependensi (author butuh authorId dari book) -------------
console.log('\n=== Promise.all + dependensi (critical path) ===');
resetClock();
t0 = performance.now();

const [bookWithAuthor, stock2] = await Promise.all([
  // rantai kecil yang sequential DI DALAM cabang paralel
  (async () => {
    const b = await getBook('B-001');
    const a = await getAuthor(b.authorId);
    return { ...b, author: a.name };
  })(),
  getStock('B-001'),
]);
console.log('Hasil :', bookWithAuthor.title, 'oleh', bookWithAuthor.author, '| stok', stock2.qty);
console.log(`Total : ${Math.round(performance.now() - t0)}ms (critical path 300 + 150)`);

// --- Skenario 3: gagal → Promise.all reject, TAPI promise lain tetap jalan -----
console.log('\n=== Promise.all: promo gagal TANPA AbortController ===');
resetClock();
t0 = performance.now();
try {
  await Promise.all([getBook('B-001'), getReviews('B-001'), getPromoBroken('B-001')]);
} catch (err) {
  console.log(`Error : ${(err as Error).message} @${Math.round(performance.now() - t0)}ms`);
  console.log('        ...perhatikan: book & review tetap selesai di belakang layar (sia-sia)');
}
await new Promise((r) => setTimeout(r, 300)); // beri waktu agar log "selesai" terlihat

// --- Skenario 4: gagal + AbortController → sisanya ikut dibatalkan ------------
console.log('\n=== Promise.all: promo gagal DENGAN AbortController ===');
resetClock();
t0 = performance.now();
const controller = new AbortController();
const { signal } = controller;

// helper: bila satu task gagal, batalkan yang lain
const cancelOnError = <T>(p: Promise<T>): Promise<T> =>
  p.catch((err) => {
    controller.abort(err);
    throw err;
  });

try {
  await Promise.all([
    cancelOnError(getBook('B-001', signal)),
    cancelOnError(getReviews('B-001', signal)),
    cancelOnError(getPromoBroken('B-001', signal)),
  ]);
} catch (err) {
  console.log(`Error : ${(err as Error).message} @${Math.round(performance.now() - t0)}ms`);
}
