import java.time.Duration;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.stream.IntStream;

/**
 * Virtual Thread (Java 21+, JEP 444): thread ringan yang dikelola JVM.
 * Saat virtual thread memanggil operasi blocking (sleep, socket, JDBC),
 * JVM "melepas" carrier thread-nya sehingga bisa dipakai virtual thread lain.
 *
 *   java VirtualThreadExample.java
 */
public class VirtualThreadExample {

    public static void main(String[] args) throws Exception {
        System.out.println("=== Agregasi detail buku dengan virtual thread ===");
        Sim.resetClock();
        long t0 = System.currentTimeMillis();

        // Satu virtual thread baru untuk SETIAP task. Tidak perlu pooling.
        try (ExecutorService vt = Executors.newVirtualThreadPerTaskExecutor()) {
            Future<Sim.Book> book = vt.submit(() -> Sim.getBook("B-001"));
            Future<Sim.Stock> stock = vt.submit(() -> Sim.getStock("B-001"));
            Future<List<Sim.Review>> reviews = vt.submit(() -> Sim.getReviews("B-001"));
            Future<Sim.Promo> promo = vt.submit(() -> Sim.getPromo("B-001"));

            var detail = new Sim.BookDetail(book.get(), stock.get(), reviews.get(), promo.get());
            System.out.println("Hasil : " + detail);
        }
        System.out.println("Total : " + (System.currentTimeMillis() - t0) + "ms");

        System.out.println("\n=== Skala: 100.000 task blocking @1 detik ===");
        t0 = System.currentTimeMillis();
        try (ExecutorService vt = Executors.newVirtualThreadPerTaskExecutor()) {
            IntStream.range(0, 100_000).forEach(i -> vt.submit(() -> {
                Thread.sleep(Duration.ofSeconds(1)); // anggap saja HTTP call 1 detik
                return i;
            }));
        } // close() menunggu semua task selesai
        System.out.println("100.000 virtual thread selesai dalam " + (System.currentTimeMillis() - t0) + "ms");
        System.out.println("(Dengan fixed pool 200 platform thread, ini butuh ±500 detik)");

        System.out.println("\n=== Membuat virtual thread secara langsung ===");
        Thread t = Thread.ofVirtual().name("vt-manual").start(() ->
                System.out.println("Halo dari " + Thread.currentThread()));
        t.join();
    }
}
