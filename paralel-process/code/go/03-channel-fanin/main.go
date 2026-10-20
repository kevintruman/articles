// Channel fan-out / fan-in dengan deadline: hasil parsial (graceful degradation).
//
// Kita memberi "anggaran waktu" 350ms. Review-service (400ms) tidak akan
// sempat, sehingga halaman tetap tampil tanpa review daripada lambat.
//
//	go run ./03-channel-fanin
package main

import (
	"context"
	"fmt"
	"time"

	"paralelprocess/internal/sim"
)

// result adalah "amplop" yang dikirim tiap goroutine lewat channel.
type result struct {
	source string
	value  any
	err    error
}

func main() {
	sim.ResetClock()
	start := time.Now()

	ctx, cancel := context.WithTimeout(context.Background(), 350*time.Millisecond)
	defer cancel()

	const id = "B-001"
	tasks := map[string]func(context.Context) (any, error){
		"book":    func(ctx context.Context) (any, error) { return sim.GetBook(ctx, id) },
		"stock":   func(ctx context.Context) (any, error) { return sim.GetStock(ctx, id) },
		"reviews": func(ctx context.Context) (any, error) { return sim.GetReviews(ctx, id) },
		"promo":   func(ctx context.Context) (any, error) { return sim.GetPromo(ctx, id) },
	}

	// Buffered sebesar jumlah task: goroutine yang terlambat tetap bisa
	// mengirim hasil walaupun main sudah berhenti membaca → tidak ada goroutine leak.
	results := make(chan result, len(tasks))

	// FAN-OUT: satu goroutine per task.
	for name, fn := range tasks {
		go func() {
			v, err := fn(ctx)
			results <- result{source: name, value: v, err: err}
		}()
	}

	// FAN-IN: kumpulkan hasil sampai semua datang ATAU deadline habis.
	var detail sim.BookDetail
	missing := map[string]bool{"book": true, "stock": true, "reviews": true, "promo": true}

collect:
	for range len(tasks) {
		select {
		case r := <-results:
			if r.err != nil {
				continue // error per service tidak menggagalkan seluruh halaman
			}
			delete(missing, r.source)
			switch v := r.value.(type) {
			case sim.Book:
				detail.Book = v
			case sim.Stock:
				detail.Stock = v
			case []sim.Review:
				detail.Reviews = v
			case sim.Promo:
				detail.Promo = &v
			}
		case <-ctx.Done():
			break collect
		}
	}

	fmt.Println("\nHasil  :", detail)
	fmt.Println("Absen  :", keys(missing))
	fmt.Println("Total  :", time.Since(start).Round(time.Millisecond), "(dibatasi deadline 350ms)")
}

func keys(m map[string]bool) []string {
	out := make([]string, 0, len(m))
	for k := range m {
		out = append(out, k)
	}
	return out
}
