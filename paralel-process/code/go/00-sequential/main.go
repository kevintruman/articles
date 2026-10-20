// Baseline: memanggil empat service secara berurutan (sequential).
// Total latency = 300 + 200 + 400 + 250 = ±1150ms.
//
//	go run ./00-sequential
package main

import (
	"context"
	"fmt"
	"log"
	"time"

	"paralelprocess/internal/sim"
)

func main() {
	ctx := context.Background()
	start := time.Now()

	book, err := sim.GetBook(ctx, "B-001")
	if err != nil {
		log.Fatal(err)
	}
	stock, err := sim.GetStock(ctx, "B-001")
	if err != nil {
		log.Fatal(err)
	}
	reviews, err := sim.GetReviews(ctx, "B-001")
	if err != nil {
		log.Fatal(err)
	}
	promo, err := sim.GetPromo(ctx, "B-001")
	if err != nil {
		log.Fatal(err)
	}

	detail := sim.BookDetail{Book: book, Stock: stock, Reviews: reviews, Promo: &promo}
	fmt.Println("\nHasil :", detail)
	fmt.Println("Total :", time.Since(start).Round(time.Millisecond), "(sequential)")
}
