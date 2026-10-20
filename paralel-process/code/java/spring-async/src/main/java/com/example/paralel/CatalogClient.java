package com.example.paralel;

import java.util.List;
import java.util.concurrent.CompletableFuture;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Component;

import com.example.paralel.Models.Book;
import com.example.paralel.Models.Promo;
import com.example.paralel.Models.Review;
import com.example.paralel.Models.Stock;

/**
 * Klien ke service lain. Setiap method @Async dijalankan Spring di thread
 * "ioExecutor" melalui proxy, dan langsung mengembalikan CompletableFuture
 * ke pemanggil.
 *
 * PENTING: method @Async harus public dan dipanggil dari BEAN LAIN.
 * Memanggilnya dari class yang sama (this.getBook()) melewati proxy,
 * sehingga berjalan synchronous.
 */
@Component
public class CatalogClient {

    private static final Logger log = LoggerFactory.getLogger(CatalogClient.class);

    @Async("ioExecutor")
    public CompletableFuture<Book> getBook(String id) {
        simulateIo("book-service", 300);
        return CompletableFuture.completedFuture(new Book(id, "Belajar Concurrency", "A-42"));
    }

    @Async("ioExecutor")
    public CompletableFuture<Stock> getStock(String id) {
        simulateIo("stock-service", 200);
        return CompletableFuture.completedFuture(new Stock(id, 17));
    }

    @Async("ioExecutor")
    public CompletableFuture<List<Review>> getReviews(String id) {
        simulateIo("review-service", 400);
        return CompletableFuture.completedFuture(List.of(
                new Review("rina", 5, "Sangat jelas"),
                new Review("budi", 4, "Contohnya membantu")));
    }

    @Async("ioExecutor")
    public CompletableFuture<Promo> getPromo(String id, boolean down) {
        if (down) {
            log.info("promo-service mulai");
            sleep(150);
            // Exception di method @Async ber-return CompletableFuture
            // akan membuat future tersebut "completed exceptionally".
            throw new IllegalStateException("promo-service: 503 service unavailable");
        }
        simulateIo("promo-service", 250);
        return CompletableFuture.completedFuture(new Promo("HEMAT10", 10));
    }

    private static void simulateIo(String service, long ms) {
        log.info("{} mulai", service);
        sleep(ms);
        log.info("{} selesai ({}ms)", service, ms);
    }

    private static void sleep(long ms) {
        try {
            Thread.sleep(ms);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("dibatalkan", e);
        }
    }
}
