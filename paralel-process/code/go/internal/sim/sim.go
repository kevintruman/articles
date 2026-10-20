// Package sim berisi "service palsu" untuk halaman detail buku.
//
// Setiap fungsi mensimulasikan operasi I/O (query database atau HTTP call
// ke service lain) menggunakan timer. Selama "menunggu", goroutine tidak
// memakai CPU sama sekali — persis seperti menunggu response jaringan.
package sim

import (
	"context"
	"errors"
	"fmt"
	"sync"
	"time"
)

type Book struct {
	ID       string
	Title    string
	AuthorID string
}

type Stock struct {
	BookID string
	Qty    int
}

type Review struct {
	User    string
	Rating  int
	Comment string
}

type Promo struct {
	Code     string
	Discount int
}

// BookDetail adalah hasil agregasi dari empat service.
type BookDetail struct {
	Book    Book
	Stock   Stock
	Reviews []Review
	Promo   *Promo // nil artinya promo tidak tersedia
}

func (d BookDetail) String() string {
	promo := "tidak ada"
	if d.Promo != nil {
		promo = fmt.Sprintf("%s (-%d%%)", d.Promo.Code, d.Promo.Discount)
	}
	return fmt.Sprintf("%q | stok=%d | review=%d | promo=%s",
		d.Book.Title, d.Stock.Qty, len(d.Reviews), promo)
}

var ErrPromoDown = errors.New("promo-service: 503 service unavailable")

var (
	mu    sync.Mutex
	start = time.Now()
)

// ResetClock mengatur ulang titik nol untuk log timestamp.
func ResetClock() {
	mu.Lock()
	start = time.Now()
	mu.Unlock()
}

// Elapsed mengembalikan durasi sejak ResetClock terakhir.
func Elapsed() time.Duration {
	mu.Lock()
	defer mu.Unlock()
	return time.Since(start).Round(time.Millisecond)
}

// Log mencetak pesan dengan timestamp relatif, misalnya "[+ 300ms]".
func Log(name, msg string) {
	fmt.Printf("[+%5dms] %-16s %s\n", Elapsed().Milliseconds(), name, msg)
}

// io mensimulasikan latency I/O dan menghormati pembatalan context.
func io(ctx context.Context, name string, d time.Duration) error {
	Log(name, "mulai")
	timer := time.NewTimer(d)
	defer timer.Stop()

	select {
	case <-timer.C:
		Log(name, fmt.Sprintf("selesai (%v)", d))
		return nil
	case <-ctx.Done():
		Log(name, "DIBATALKAN: "+ctx.Err().Error())
		return ctx.Err()
	}
}

func GetBook(ctx context.Context, id string) (Book, error) {
	if err := io(ctx, "book-service", 300*time.Millisecond); err != nil {
		return Book{}, err
	}
	return Book{ID: id, Title: "Belajar Concurrency", AuthorID: "A-42"}, nil
}

func GetStock(ctx context.Context, id string) (Stock, error) {
	if err := io(ctx, "stock-service", 200*time.Millisecond); err != nil {
		return Stock{}, err
	}
	return Stock{BookID: id, Qty: 17}, nil
}

func GetReviews(ctx context.Context, id string) ([]Review, error) {
	if err := io(ctx, "review-service", 400*time.Millisecond); err != nil {
		return nil, err
	}
	return []Review{
		{User: "rina", Rating: 5, Comment: "Sangat jelas"},
		{User: "budi", Rating: 4, Comment: "Contohnya membantu"},
	}, nil
}

func GetPromo(ctx context.Context, id string) (Promo, error) {
	if err := io(ctx, "promo-service", 250*time.Millisecond); err != nil {
		return Promo{}, err
	}
	return Promo{Code: "HEMAT10", Discount: 10}, nil
}

// GetPromoBroken mensimulasikan service yang gagal setelah 150ms.
func GetPromoBroken(ctx context.Context, id string) (Promo, error) {
	Log("promo-service", "mulai")
	select {
	case <-time.After(150 * time.Millisecond):
		Log("promo-service", "GAGAL: "+ErrPromoDown.Error())
		return Promo{}, ErrPromoDown
	case <-ctx.Done():
		return Promo{}, ctx.Err()
	}
}
