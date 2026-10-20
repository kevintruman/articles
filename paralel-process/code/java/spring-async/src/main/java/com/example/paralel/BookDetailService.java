package com.example.paralel;

import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

import com.example.paralel.Models.Book;
import com.example.paralel.Models.BookDetail;
import com.example.paralel.Models.Promo;
import com.example.paralel.Models.Review;
import com.example.paralel.Models.Stock;

@Service
public class BookDetailService {

    private static final Logger log = LoggerFactory.getLogger(BookDetailService.class);

    private final CatalogClient client;

    public BookDetailService(CatalogClient client) {
        this.client = client;
    }

    /** Paralel: keempat call dimulai bersamaan, total ≈ call paling lambat (±400ms). */
    public BookDetail fetchParallel(String id, boolean promoDown) {
        CompletableFuture<Book> book = client.getBook(id);
        CompletableFuture<Stock> stock = client.getStock(id);
        CompletableFuture<List<Review>> reviews = client.getReviews(id);
        CompletableFuture<Promo> promo = client.getPromo(id, promoDown)
                .exceptionally(ex -> {
                    log.warn("promo gagal, lanjut tanpa promo: {}", ex.getMessage());
                    return null; // graceful degradation
                });

        return CompletableFuture.allOf(book, stock, reviews, promo)
                .orTimeout(2, TimeUnit.SECONDS) // jangan pernah menunggu tanpa batas
                .thenApply(v -> new BookDetail(book.join(), stock.join(), reviews.join(), promo.join()))
                .join();
    }

    /** Sequential: menunggu (join) setiap call sebelum memulai call berikutnya (±1150ms). */
    public BookDetail fetchSequential(String id) {
        Book book = client.getBook(id).join();
        Stock stock = client.getStock(id).join();
        List<Review> reviews = client.getReviews(id).join();
        Promo promo = client.getPromo(id, false).join();
        return new BookDetail(book, stock, reviews, promo);
    }
}
