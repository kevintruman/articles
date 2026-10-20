package com.example.paralel;

import java.util.UUID;
import java.util.function.Supplier;

import org.slf4j.MDC;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import com.example.paralel.Models.BookDetail;
import com.example.paralel.Models.BookPage;

@RestController
@RequestMapping("/books")
public class BookController {

    private final BookDetailService service;
    private final ActivityTracker tracker;

    public BookController(BookDetailService service, ActivityTracker tracker) {
        this.service = service;
        this.tracker = tracker;
    }

    // curl localhost:8080/books/B-001
    // curl "localhost:8080/books/B-001?promoDown=true"
    @GetMapping("/{id}")
    public BookPage parallel(@PathVariable String id,
                             @RequestParam(defaultValue = "false") boolean promoDown) {
        return timed("parallel", () -> {
            tracker.trackView(id); // fire-and-forget, tidak menambah latency
            return service.fetchParallel(id, promoDown);
        });
    }

    // curl localhost:8080/books/B-001/sequential
    @GetMapping("/{id}/sequential")
    public BookPage sequential(@PathVariable String id) {
        return timed("sequential", () -> service.fetchSequential(id));
    }

    private static BookPage timed(String mode, Supplier<BookDetail> work) {
        MDC.put("reqId", UUID.randomUUID().toString().substring(0, 8));
        try {
            long t0 = System.currentTimeMillis();
            BookDetail detail = work.get();
            return new BookPage(mode, System.currentTimeMillis() - t0, detail);
        } finally {
            MDC.remove("reqId");
        }
    }
}
