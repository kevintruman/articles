// Worker pool & semaphore: membatasi jumlah pekerjaan yang berjalan bersamaan.
//
// Skenario: mengirim 12 email notifikasi (masing-masing ±100ms I/O),
// tetapi SMTP server hanya mengizinkan 4 koneksi sekaligus.
//
//	go run ./04-worker-pool
package main

import (
	"context"
	"fmt"
	"sync"
	"time"

	"golang.org/x/sync/semaphore"

	"paralelprocess/internal/sim"
)

type job struct {
	id    int
	email string
}

type outcome struct {
	jobID    int
	workerID int
}

func sendEmail(who string, j job) {
	sim.Log(who, "kirim ke "+j.email)
	time.Sleep(100 * time.Millisecond) // simulasi I/O ke SMTP
}

// workerPool: N goroutine tetap yang membaca dari satu channel jobs.
func workerPool(jobs []job, workers int) []outcome {
	jobCh := make(chan job)
	outCh := make(chan outcome, len(jobs))

	var wg sync.WaitGroup
	for w := 1; w <= workers; w++ {
		wg.Go(func() {
			for j := range jobCh { // berhenti otomatis saat jobCh ditutup
				sendEmail(fmt.Sprintf("worker-%d", w), j)
				outCh <- outcome{jobID: j.id, workerID: w}
			}
		})
	}

	for _, j := range jobs {
		jobCh <- j
	}
	close(jobCh) // sinyal "tidak ada pekerjaan lagi"
	wg.Wait()
	close(outCh)

	var out []outcome
	for o := range outCh {
		out = append(out, o)
	}
	return out
}

// weightedSemaphore: satu goroutine per job, tetapi hanya `limit` yang
// boleh masuk ke bagian kritis secara bersamaan.
func weightedSemaphore(ctx context.Context, jobs []job, limit int64) error {
	sem := semaphore.NewWeighted(limit)
	var wg sync.WaitGroup

	for _, j := range jobs {
		if err := sem.Acquire(ctx, 1); err != nil { // blok jika slot penuh
			return err
		}
		wg.Go(func() {
			defer sem.Release(1)
			sendEmail(fmt.Sprintf("goroutine-%02d", j.id), j)
		})
	}
	wg.Wait()
	return nil
}

func main() {
	jobs := make([]job, 12)
	for i := range jobs {
		jobs[i] = job{id: i + 1, email: fmt.Sprintf("user%02d@mail.test", i+1)}
	}

	fmt.Println("=== Worker pool (4 worker, 12 job) ===")
	sim.ResetClock()
	start := time.Now()
	out := workerPool(jobs, 4)
	fmt.Printf("Terkirim: %d email | Total: %v (12 job / 4 worker × 100ms)\n",
		len(out), time.Since(start).Round(time.Millisecond))

	fmt.Println("\n=== Semaphore (limit 4, 12 job) ===")
	sim.ResetClock()
	start = time.Now()
	if err := weightedSemaphore(context.Background(), jobs, 4); err != nil {
		fmt.Println("error:", err)
	}
	fmt.Printf("Total: %v\n", time.Since(start).Round(time.Millisecond))
}
