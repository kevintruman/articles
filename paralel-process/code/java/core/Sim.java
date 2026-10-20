import java.util.List;

/**
 * "Service palsu" untuk halaman detail buku. Setiap method mensimulasikan
 * operasi I/O (query database / HTTP call) dengan Thread.sleep — selama tidur,
 * thread tidak memakai CPU, persis seperti menunggu response jaringan.
 */
final class Sim {

    record Book(String id, String title, String authorId) {}
    record Author(String id, String name) {}
    record Stock(String bookId, int qty) {}
    record Review(String user, int rating, String comment) {}
    record Promo(String code, int discount) {}

    record BookDetail(Book book, Stock stock, List<Review> reviews, Promo promo) {
        @Override
        public String toString() {
            String p = promo == null ? "tidak ada" : promo.code() + " (-" + promo.discount() + "%)";
            return "\"%s\" | stok=%d | review=%d | promo=%s"
                    .formatted(book.title(), stock.qty(), reviews.size(), p);
        }
    }

    /** Dilempar ketika thread di-interrupt (dibatalkan) saat menunggu I/O. */
    static final class CancelledException extends RuntimeException {
        CancelledException(String msg) { super(msg); }
    }

    private static volatile long start = System.nanoTime();

    static void resetClock() { start = System.nanoTime(); }

    static long elapsedMs() { return (System.nanoTime() - start) / 1_000_000; }

    static void log(String name, String msg) {
        Thread t = Thread.currentThread();
        String thread = t.isVirtual() ? "virtual#" + t.threadId() : t.getName();
        System.out.printf("[+%5dms] %-18s %-15s %s%n", elapsedMs(), thread, name, msg);
    }

    static void io(String name, long ms) {
        log(name, "mulai");
        try {
            Thread.sleep(ms);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt(); // kembalikan status interrupt
            log(name, "DIBATALKAN (interrupted)");
            throw new CancelledException(name + " dibatalkan");
        }
        log(name, "selesai (" + ms + "ms)");
    }

    static Book getBook(String id) {
        io("book-service", 300);
        return new Book(id, "Belajar Concurrency", "A-42");
    }

    static Author getAuthor(String authorId) {
        io("author-service", 150);
        return new Author(authorId, "Ratna Sari");
    }

    static Stock getStock(String id) {
        io("stock-service", 200);
        return new Stock(id, 17);
    }

    static List<Review> getReviews(String id) {
        io("review-service", 400);
        return List.of(new Review("rina", 5, "Sangat jelas"), new Review("budi", 4, "Contohnya membantu"));
    }

    static Promo getPromo(String id) {
        io("promo-service", 250);
        return new Promo("HEMAT10", 10);
    }

    /** Mensimulasikan service yang gagal setelah 150ms. */
    static Promo getPromoBroken(String id) {
        log("promo-service", "mulai");
        try {
            Thread.sleep(150);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new CancelledException("promo-service dibatalkan");
        }
        log("promo-service", "GAGAL: 503 service unavailable");
        throw new IllegalStateException("promo-service: 503 service unavailable");
    }

    private Sim() {}
}
