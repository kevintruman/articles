// sync.WaitGroup: menunggu sekumpulan goroutine selesai.
// Total latency ≈ max(300, 200, 400, 250) = ±400ms.
//
//	go run ./01-waitgroup
//	go run -race ./01-waitgroup   # cek data race
package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"sync"
	"time"

	"paralelprocess/internal/sim"
)

// fetchClassic memakai pola klasik Add/Done yang berlaku di semua versi Go.
func fetchClassic(ctx context.Context, id string) (sim.BookDetail, error) {
	var (
		wg     sync.WaitGroup
		detail sim.BookDetail
		promo  sim.Promo
		errs   [4]error // setiap goroutine menulis ke slot miliknya sendiri → tidak ada race
	)

	wg.Add(4) // harus dipanggil SEBELUM goroutine dijalankan
	go func() {
		defer wg.Done()
		detail.Book, errs[0] = sim.GetBook(ctx, id)
	}()
	go func() {
		defer wg.Done()
		detail.Stock, errs[1] = sim.GetStock(ctx, id)
	}()
	go func() {
		defer wg.Done()
		detail.Reviews, errs[2] = sim.GetReviews(ctx, id)
	}()
	go func() {
		defer wg.Done()
		promo, errs[3] = sim.GetPromo(ctx, id)
	}()
	wg.Wait() // blok sampai counter kembali ke 0

	if err := errors.Join(errs[:]...); err != nil {
		return sim.BookDetail{}, err
	}
	detail.Promo = &promo
	return detail, nil
}

// fetchWithGo memakai method WaitGroup.Go (Go 1.25+) yang otomatis
// melakukan Add(1) dan defer Done().
func fetchWithGo(ctx context.Context, id string) (sim.BookDetail, error) {
	var (
		wg     sync.WaitGroup
		detail sim.BookDetail
		promo  sim.Promo
		errs   [4]error
	)

	wg.Go(func() { detail.Book, errs[0] = sim.GetBook(ctx, id) })
	wg.Go(func() { detail.Stock, errs[1] = sim.GetStock(ctx, id) })
	wg.Go(func() { detail.Reviews, errs[2] = sim.GetReviews(ctx, id) })
	wg.Go(func() { promo, errs[3] = sim.GetPromo(ctx, id) })
	wg.Wait()

	if err := errors.Join(errs[:]...); err != nil {
		return sim.BookDetail{}, err
	}
	detail.Promo = &promo
	return detail, nil
}

func main() {
	ctx := context.Background()

	fmt.Println("=== WaitGroup klasik (Add/Done) ===")
	sim.ResetClock()
	start := time.Now()
	detail, err := fetchClassic(ctx, "B-001")
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println("Hasil :", detail)
	fmt.Println("Total :", time.Since(start).Round(time.Millisecond))

	fmt.Println("\n=== WaitGroup.Go (Go 1.25+) ===")
	sim.ResetClock()
	start = time.Now()
	detail, err = fetchWithGo(ctx, "B-001")
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println("Hasil :", detail)
	fmt.Println("Total :", time.Since(start).Round(time.Millisecond))
}
