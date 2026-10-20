package com.example.paralel;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

import com.example.paralel.Models.BookDetail;

@SpringBootTest
class BookDetailServiceTest {

    @Autowired
    BookDetailService service;

    @Test
    void parallelLatencyIsBoundedBySlowestCall() {
        long t0 = System.currentTimeMillis();
        BookDetail detail = service.fetchParallel("B-001", false);
        long elapsed = System.currentTimeMillis() - t0;

        assertThat(detail.reviews()).hasSize(2);
        assertThat(elapsed).isBetween(400L, 700L); // ≈ max(300, 200, 400, 250)
    }

    @Test
    void sequentialLatencyIsSumOfAllCalls() {
        long t0 = System.currentTimeMillis();
        service.fetchSequential("B-001");
        long elapsed = System.currentTimeMillis() - t0;

        assertThat(elapsed).isGreaterThanOrEqualTo(1150L); // 300 + 200 + 400 + 250
    }

    @Test
    void promoFailureDegradesGracefully() {
        BookDetail detail = service.fetchParallel("B-001", true);

        assertThat(detail.promo()).isNull();
        assertThat(detail.book()).isNotNull();
    }
}
