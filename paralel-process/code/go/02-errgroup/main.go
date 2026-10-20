// errgroup: WaitGroup + propagasi error + pembatalan context + limit.
//
//	go run ./02-errgroup
package main

import (
	"context"
	"fmt"
	"time"

	"golang.org/x/sync/errgroup"

	"paralelprocess/internal/sim"
)

type promoFunc func(context.Context, string) (sim.Promo, error)

func fetchDetail(ctx context.Context, id string, getPromo promoFunc) (sim.BookDetail, error) {
	// ctx turunan akan otomatis dibatalkan begitu ada satu goroutine yang return error.
	g, ctx := errgroup.WithContext(ctx)

	var (
		detail sim.BookDetail
		promo  sim.Promo
	)

	g.Go(func() (err error) {
		detail.Book, err = sim.GetBook(ctx, id)
		return err
	})
	g.Go(func() (err error) {
		detail.Stock, err = sim.GetStock(ctx, id)
		return err
	})
	g.Go(func() (err error) {
		detail.Reviews, err = sim.GetReviews(ctx, id)
		return err
	})
	g.Go(func() (err error) {
		promo, err = getPromo(ctx, id)
		return err
	})

	// Wait mengembalikan error PERTAMA yang terjadi (bukan semua error).
	if err := g.Wait(); err != nil {
		return sim.BookDetail{}, err
	}
	detail.Promo = &promo
	return detail, nil
}

// fetchMany memproses banyak ID dengan concurrency maksimal `limit`.
func fetchMany(ctx context.Context, ids []string, limit int) ([]sim.Stock, error) {
	g, ctx := errgroup.WithContext(ctx)
	g.SetLimit(limit) // g.Go akan blok jika sudah ada `limit` goroutine aktif

	results := make([]sim.Stock, len(ids)) // tiap goroutine menulis index-nya sendiri
	for i, id := range ids {
		g.Go(func() (err error) {
			results[i], err = sim.GetStock(ctx, id)
			return err
		})
	}
	return results, g.Wait()
}

func main() {
	ctx := context.Background()

	fmt.Println("=== Skenario 1: semua service sukses ===")
	sim.ResetClock()
	start := time.Now()
	detail, err := fetchDetail(ctx, "B-001", sim.GetPromo)
	fmt.Println("Hasil :", detail, "| err:", err)
	fmt.Println("Total :", time.Since(start).Round(time.Millisecond))

	fmt.Println("\n=== Skenario 2: promo-service gagal → sisanya dibatalkan ===")
	sim.ResetClock()
	start = time.Now()
	_, err = fetchDetail(ctx, "B-001", sim.GetPromoBroken)
	fmt.Println("Error :", err)
	fmt.Println("Total :", time.Since(start).Round(time.Millisecond), "(tidak perlu menunggu review 400ms)")

	fmt.Println("\n=== Skenario 3: 8 request dengan SetLimit(3) ===")
	sim.ResetClock()
	start = time.Now()
	ids := []string{"B-1", "B-2", "B-3", "B-4", "B-5", "B-6", "B-7", "B-8"}
	stocks, err := fetchMany(ctx, ids, 3)
	fmt.Printf("Hasil : %d stok | err: %v\n", len(stocks), err)
	fmt.Println("Total :", time.Since(start).Round(time.Millisecond), "(ceil(8/3) gelombang × 200ms)")
}
