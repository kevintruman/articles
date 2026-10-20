import java.util.List;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

/**
 * ExecutorService + Future: thread pool yang dikelola JDK.
 * Thread dipakai ulang, task bisa mengembalikan nilai (Callable), dan
 * error dibungkus dalam ExecutionException.
 *
 *   java ExecutorServiceExample.java
 */
public class ExecutorServiceExample {

    public static void main(String[] args) throws Exception {
        // ExecutorService implements AutoCloseable sejak Java 19:
        // close() menunggu semua task selesai lalu mematikan pool.
        try (ExecutorService pool = Executors.newFixedThreadPool(4)) {

            System.out.println("=== submit() + Future.get() ===");
            Sim.resetClock();
            long t0 = System.currentTimeMillis();

            Future<Sim.Book> book = pool.submit(() -> Sim.getBook("B-001"));
            Future<Sim.Stock> stock = pool.submit(() -> Sim.getStock("B-001"));
            Future<List<Sim.Review>> reviews = pool.submit(() -> Sim.getReviews("B-001"));
            Future<Sim.Promo> promo = pool.submit(() -> Sim.getPromo("B-001"));

            // get() memblok sampai hasil tersedia; total ≈ task paling lambat.
            var detail = new Sim.BookDetail(book.get(), stock.get(), reviews.get(), promo.get());
            System.out.println("Hasil : " + detail);
            System.out.println("Total : " + (System.currentTimeMillis() - t0) + "ms");

            System.out.println("\n=== Future.get(timeout) + cancel() ===");
            Sim.resetClock();
            t0 = System.currentTimeMillis();
            Future<List<Sim.Review>> slow = pool.submit(() -> Sim.getReviews("B-001"));
            try {
                slow.get(250, TimeUnit.MILLISECONDS);
            } catch (TimeoutException e) {
                slow.cancel(true); // true = interrupt thread yang sedang mengerjakan
                System.out.println("Timeout 250ms → review dibatalkan, tampilkan halaman tanpa review");
            }
            System.out.println("Total : " + (System.currentTimeMillis() - t0) + "ms");

            System.out.println("\n=== Error dibungkus ExecutionException ===");
            Sim.resetClock();
            Future<Sim.Promo> broken = pool.submit(() -> Sim.getPromoBroken("B-001"));
            try {
                broken.get();
            } catch (ExecutionException e) {
                System.out.println("Penyebab: " + e.getCause().getMessage());
            }
        }
    }
}
