package com.example.paralel;

import java.util.List;

public final class Models {

    public record Book(String id, String title, String authorId) {}

    public record Stock(String bookId, int qty) {}

    public record Review(String user, int rating, String comment) {}

    public record Promo(String code, int discount) {}

    public record BookDetail(Book book, Stock stock, List<Review> reviews, Promo promo) {}

    public record BookPage(String mode, long latencyMs, BookDetail detail) {}

    private Models() {}
}
