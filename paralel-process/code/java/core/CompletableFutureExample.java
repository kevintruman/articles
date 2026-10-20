import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

/**
 * CompletableFuture: komposisi task asynchronous secara deklaratif
 * (mirip Promise di JavaScript) — chaining, combine, timeout, dan fallback.
 *
 *   java CompletableFutureExample.java
 */
public class CompletableFutureExample {

    record Page(Sim.BookDetail detail, Sim.Author author) {}

    public static void main(String[] args) {
        // Selalu berikan executor sendiri untuk I/O. Tanpa argumen executor,
        // supplyAsync memakai ForkJoinPool.commonPool() yang ukurannya ≈ jumlah core.
        try (ExecutorService io = Executors.newFixedThreadPool(8)) {

            System.out.println("=== allOf + thenCompose (dependensi) + fallback ===");
            Sim.resetClock();
            long t0 = System.currentTimeMillis();

            var book = CompletableFuture.supplyAsync(() -> Sim.getBook("B-001"), io);

            // author BERGANTUNG pada book (butuh authorId) → thenCompose.
            // Critical path: book (300ms) → author (150ms) = 450ms.
            var author = book.thenCompose(b -> CompletableFuture.supplyAsync(() -> Sim.getAuthor(b.authorId()), io));

            var stock = CompletableFuture.supplyAsync(() -> Sim.getStock("B-001"), io);
            var reviews = CompletableFuture.supplyAsync(() -> Sim.getReviews("B-001"), io);

            // Promo gagal → jangan gagalkan seluruh halaman, cukup fallback ke null.
            var promo = CompletableFuture.supplyAsync(() -> Sim.getPromoBroken("B-001"), io)
                    .exceptionally(ex -> {
                        Sim.log("promo-service", "fallback: tanpa promo (" + ex.getCause().getMessage() + ")");
                        return null;
                    });

            Page page = CompletableFuture.allOf(book, author, stock, reviews, promo)
                    .thenApply(v -> new Page(
                            new Sim.BookDetail(book.join(), stock.join(), reviews.join(), promo.join()),
                            author.join()))
                    .join();

            System.out.println("Hasil : " + page.detail() + " | penulis=" + page.author().name());
            System.out.println("Total : " + (System.currentTimeMillis() - t0) + "ms (critical path 450ms)");

            System.out.println("\n=== thenCombine + completeOnTimeout ===");
            Sim.resetClock();
            t0 = System.currentTimeMillis();

            var reviewsWithBudget = CompletableFuture.supplyAsync(() -> Sim.getReviews("B-001"), io)
                    .completeOnTimeout(List.of(), 250, TimeUnit.MILLISECONDS); // nilai default bila > 250ms

            String summary = CompletableFuture.supplyAsync(() -> Sim.getStock("B-001"), io)
                    .thenCombine(reviewsWithBudget, (s, r) -> "stok=" + s.qty() + ", review=" + r.size())
                    .join();

            System.out.println("Hasil : " + summary);
            System.out.println("Total : " + (System.currentTimeMillis() - t0) + "ms (review dipotong di 250ms)");
            // Catatan: completeOnTimeout TIDAK menghentikan task review yang sedang berjalan;
            // task tetap selesai di belakang layar. Itu sebabnya program menunggu ±400ms saat close().
        }
    }
}
