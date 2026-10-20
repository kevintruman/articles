// CPU-bound: menghitung jumlah bilangan prima di bawah N.
//
// Berbeda dengan I/O-bound, di sini goroutine benar-benar sibuk memakai CPU.
// Speedup maksimum dibatasi oleh jumlah core (GOMAXPROCS), sehingga
// menambah goroutine melebihi jumlah core tidak lagi mempercepat.
//
//	go run ./05-cpu-bound
package main

import (
	"fmt"
	"runtime"
	"sync"
	"time"
)

const limit = 8_000_000

func isPrime(n int) bool {
	if n < 2 {
		return false
	}
	if n%2 == 0 {
		return n == 2
	}
	for i := 3; i*i <= n; i += 2 {
		if n%i == 0 {
			return false
		}
	}
	return true
}

// countPrimes membagi rentang [0, limit) menjadi `parts` potongan.
func countPrimes(parts int) int {
	chunk := (limit + parts - 1) / parts
	counts := make([]int, parts)

	var wg sync.WaitGroup
	for p := range parts {
		wg.Go(func() {
			lo, hi := p*chunk, min((p+1)*chunk, limit)
			local := 0 // hitung di variabel lokal untuk menghindari false sharing
			for n := lo; n < hi; n++ {
				if isPrime(n) {
					local++
				}
			}
			counts[p] = local
		})
	}
	wg.Wait()

	total := 0
	for _, c := range counts {
		total += c
	}
	return total
}

func main() {
	cores := runtime.GOMAXPROCS(0)
	fmt.Printf("GOMAXPROCS = %d core\n\n", cores)

	var baseline time.Duration
	for _, parts := range []int{1, 2, cores, cores * 4, cores * 64} {
		start := time.Now()
		n := countPrimes(parts)
		d := time.Since(start)
		if parts == 1 {
			baseline = d
		}
		fmt.Printf("goroutine=%-5d prima=%d  waktu=%-8v speedup=%.2fx\n",
			parts, n, d.Round(time.Millisecond), float64(baseline)/float64(d))
	}
}
