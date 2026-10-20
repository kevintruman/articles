// "Service palsu" untuk halaman detail buku.
// setTimeout dari node:timers/promises mensimulasikan I/O non-blocking:
// selama menunggu, event loop bebas mengerjakan hal lain.
import { setTimeout as sleep } from 'node:timers/promises';
import { threadId } from 'node:worker_threads';

export interface Book { id: string; title: string; authorId: string }
export interface Author { id: string; name: string }
export interface Stock { bookId: string; qty: number }
export interface Review { user: string; rating: number; comment: string }
export interface Promo { code: string; discount: number }

export interface BookDetail {
  book: Book;
  stock: Stock;
  reviews: Review[];
  promo: Promo | null;
}

let start = performance.now();

export function resetClock(): void {
  start = performance.now();
}

export function elapsed(): number {
  return Math.round(performance.now() - start);
}

export function log(name: string, msg: string): void {
  const ms = String(elapsed()).padStart(5);
  console.log(`[+${ms}ms] thread#${threadId} ${name.padEnd(16)} ${msg}`);
}

export function describe(d: BookDetail): string {
  const promo = d.promo ? `${d.promo.code} (-${d.promo.discount}%)` : 'tidak ada';
  return `"${d.book.title}" | stok=${d.stock.qty} | review=${d.reviews.length} | promo=${promo}`;
}

/** Simulasi I/O yang bisa dibatalkan lewat AbortSignal. */
async function io(name: string, ms: number, signal?: AbortSignal): Promise<void> {
  log(name, 'mulai');
  try {
    await sleep(ms, undefined, { signal });
  } catch (err) {
    log(name, 'DIBATALKAN (abort)');
    throw err;
  }
  log(name, `selesai (${ms}ms)`);
}

export async function getBook(id: string, signal?: AbortSignal): Promise<Book> {
  await io('book-service', 300, signal);
  return { id, title: 'Belajar Concurrency', authorId: 'A-42' };
}

export async function getAuthor(authorId: string, signal?: AbortSignal): Promise<Author> {
  await io('author-service', 150, signal);
  return { id: authorId, name: 'Ratna Sari' };
}

export async function getStock(id: string, signal?: AbortSignal): Promise<Stock> {
  await io('stock-service', 200, signal);
  return { bookId: id, qty: 17 };
}

export async function getReviews(id: string, signal?: AbortSignal): Promise<Review[]> {
  await io('review-service', 400, signal);
  return [
    { user: 'rina', rating: 5, comment: 'Sangat jelas' },
    { user: 'budi', rating: 4, comment: 'Contohnya membantu' },
  ];
}

export async function getPromo(id: string, signal?: AbortSignal): Promise<Promo> {
  await io('promo-service', 250, signal);
  return { code: 'HEMAT10', discount: 10 };
}

/** Service yang gagal setelah 150ms. */
export async function getPromoBroken(_id: string, signal?: AbortSignal): Promise<Promo> {
  log('promo-service', 'mulai');
  await sleep(150, undefined, { signal });
  log('promo-service', 'GAGAL: 503 service unavailable');
  throw new Error('promo-service: 503 service unavailable');
}
