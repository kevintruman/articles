// Dijalankan di thread terpisah oleh 05-worker-threads.ts.
import { parentPort, workerData } from 'node:worker_threads';
import { countPrimes } from './primes.ts';

const { lo, hi } = workerData as { lo: number; hi: number };
parentPort!.postMessage(countPrimes(lo, hi));
