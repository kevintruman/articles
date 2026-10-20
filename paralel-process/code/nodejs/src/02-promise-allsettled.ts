// Promise.allSettled: tunggu SEMUA selesai (sukses maupun gagal), tidak pernah reject.
// Cocok untuk graceful degradation: halaman tetap tampil walau sebagian data gagal.
//
//   node src/02-promise-allsettled.ts
import { describe, getBook, getPromoBroken, getReviews, getStock, resetClock } from './sim.ts';

resetClock();
const t0 = performance.now();

const [book, stock, reviews, promo] = await Promise.allSettled([
  getBook('B-001'),
  getStock('B-001'),
  getReviews('B-001'),
  getPromoBroken('B-001'),
]);

// Setiap elemen berbentuk { status: 'fulfilled', value } atau { status: 'rejected', reason }.
for (const [name, r] of Object.entries({ book, stock, reviews, promo })) {
  console.log(
    `  ${name.padEnd(8)} → ${r.status}`,
    r.status === 'rejected' ? `(${(r.reason as Error).message})` : '',
  );
}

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

console.log('\nHasil :', describe(detail));
console.log(`Total : ${Math.round(performance.now() - t0)}ms (menunggu yang paling lambat)`);
