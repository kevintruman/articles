import java.util.List;
import java.util.concurrent.StructuredTaskScope;
import java.util.concurrent.StructuredTaskScope.Subtask;

/**
 * Structured Concurrency (PREVIEW di Java 25, JEP 505).
 * Sub-task "hidup dan mati" di dalam satu scope: bila satu gagal, sisanya
 * otomatis dibatalkan, dan tidak ada thread yang bocor keluar dari blok try.
 *
 * API preview bisa berubah antar versi JDK. File ini ditulis untuk JDK 25:
 *
 *   java --enable-preview StructuredConcurrencyExample.java
 */
public class StructuredConcurrencyExample {

    interface PromoSource { Sim.Promo get(String id); }

    static Sim.BookDetail fetch(String id, PromoSource promoSource) throws InterruptedException {
        // open() tanpa argumen = Joiner.awaitAllSuccessfulOrThrow():
        // tunggu semua sukses, atau batalkan sisanya begitu ada yang gagal.
        try (var scope = StructuredTaskScope.open()) {
            Subtask<Sim.Book> book = scope.fork(() -> Sim.getBook(id));
            Subtask<Sim.Stock> stock = scope.fork(() -> Sim.getStock(id));
            Subtask<List<Sim.Review>> reviews = scope.fork(() -> Sim.getReviews(id));
            Subtask<Sim.Promo> promo = scope.fork(() -> promoSource.get(id));

            scope.join(); // melempar FailedException bila ada sub-task yang gagal

            return new Sim.BookDetail(book.get(), stock.get(), reviews.get(), promo.get());
        }
    }

    public static void main(String[] args) throws Exception {
        System.out.println("=== Semua sukses ===");
        Sim.resetClock();
        long t0 = System.currentTimeMillis();
        System.out.println("Hasil : " + fetch("B-001", Sim::getPromo));
        System.out.println("Total : " + (System.currentTimeMillis() - t0) + "ms");

        System.out.println("\n=== promo-service gagal → sub-task lain di-interrupt ===");
        Sim.resetClock();
        t0 = System.currentTimeMillis();
        try {
            fetch("B-001", Sim::getPromoBroken);
        } catch (StructuredTaskScope.FailedException e) {
            System.out.println("Error : " + e.getCause().getMessage());
        }
        System.out.println("Total : " + (System.currentTimeMillis() - t0) + "ms");
    }
}
