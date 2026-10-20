import java.util.List;
import java.util.concurrent.atomic.AtomicReference;

/**
 * java.lang.Thread (platform thread): satu Thread Java = satu thread OS.
 * Paling dasar dan paling "manual": tidak ada return value, error harus
 * ditangkap sendiri, dan kita wajib join() satu per satu.
 *
 *   java PlatformThreadExample.java
 */
public class PlatformThreadExample {

    public static void main(String[] args) throws InterruptedException {
        long t0 = System.currentTimeMillis();

        // AtomicReference dipakai sebagai "wadah" hasil yang aman dibaca thread lain.
        var book = new AtomicReference<Sim.Book>();
        var stock = new AtomicReference<Sim.Stock>();
        var reviews = new AtomicReference<List<Sim.Review>>();
        var promo = new AtomicReference<Sim.Promo>();
        var error = new AtomicReference<Throwable>();

        Thread.UncaughtExceptionHandler onError = (t, e) -> error.compareAndSet(null, e);

        Thread[] threads = {
            new Thread(() -> book.set(Sim.getBook("B-001")), "t-book"),
            new Thread(() -> stock.set(Sim.getStock("B-001")), "t-stock"),
            new Thread(() -> reviews.set(Sim.getReviews("B-001")), "t-review"),
            // Java 21+: builder API untuk platform thread
            Thread.ofPlatform().name("t-promo").unstarted(() -> promo.set(Sim.getPromo("B-001"))),
        };

        for (Thread t : threads) {
            t.setUncaughtExceptionHandler(onError);
            t.start();
        }
        for (Thread t : threads) {
            t.join(); // happens-before: semua tulisan di thread t terlihat setelah join()
        }

        if (error.get() != null) {
            throw new RuntimeException("salah satu service gagal", error.get());
        }

        var detail = new Sim.BookDetail(book.get(), stock.get(), reviews.get(), promo.get());
        System.out.println("\nHasil : " + detail);
        System.out.println("Total : " + (System.currentTimeMillis() - t0) + "ms");
    }
}
