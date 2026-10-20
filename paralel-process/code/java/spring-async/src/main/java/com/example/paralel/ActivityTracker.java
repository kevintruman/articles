package com.example.paralel;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Component;

/**
 * Contoh @Async void (fire-and-forget): pemanggil tidak menunggu hasilnya.
 * Cocok untuk pekerjaan sampingan seperti analytics atau audit log.
 * Error ditangani AsyncUncaughtExceptionHandler di AsyncConfig.
 */
@Component
public class ActivityTracker {

    private static final Logger log = LoggerFactory.getLogger(ActivityTracker.class);

    @Async("ioExecutor")
    public void trackView(String bookId) {
        try {
            Thread.sleep(500); // misalnya kirim event ke Kafka / analytics
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return;
        }
        log.info("view buku {} tercatat (user tidak ikut menunggu 500ms ini)", bookId);
    }
}
