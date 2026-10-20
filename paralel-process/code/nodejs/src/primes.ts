// Pekerjaan CPU-bound murni: menghitung bilangan prima pada rentang [lo, hi).
export function isPrime(n: number): boolean {
  if (n < 2) return false;
  if (n % 2 === 0) return n === 2;
  for (let i = 3; i * i <= n; i += 2) {
    if (n % i === 0) return false;
  }
  return true;
}

export function countPrimes(lo: number, hi: number): number {
  let count = 0;
  for (let n = lo; n < hi; n++) {
    if (isPrime(n)) count++;
  }
  return count;
}
