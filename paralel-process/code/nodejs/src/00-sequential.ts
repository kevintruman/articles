// Baseline: await satu per satu → total = 300 + 200 + 400 + 250 = ±1150ms.
//
//   node src/00-sequential.ts
import { describe, getBook, getPromo, getReviews, getStock } from './sim.ts';

const t0 = performance.now();

const book = await getBook('B-001');
const stock = await getStock('B-001');     // baru dimulai setelah book selesai
const reviews = await getReviews('B-001'); // baru dimulai setelah stock selesai
const promo = await getPromo('B-001');

console.log('\nHasil :', describe({ book, stock, reviews, promo }));
console.log(`Total : ${Math.round(performance.now() - t0)}ms (sequential)`);
