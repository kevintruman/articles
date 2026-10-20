package com.example.paralel;

import java.lang.reflect.Method;
import java.util.Map;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.aop.interceptor.AsyncUncaughtExceptionHandler;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.task.SimpleAsyncTaskExecutor;
import org.springframework.core.task.TaskDecorator;
import org.springframework.scheduling.annotation.AsyncConfigurer;
import org.springframework.scheduling.annotation.EnableAsync;
import org.springframework.scheduling.concurrent.ThreadPoolTaskExecutor;

@Configuration
@EnableAsync // tanpa anotasi ini, @Async diabaikan dan method berjalan synchronous
public class AsyncConfig implements AsyncConfigurer {

    private static final Logger log = LoggerFactory.getLogger(AsyncConfig.class);

    /**
     * Mode default: thread pool platform thread yang ukurannya kita tentukan sendiri.
     * Aktif bila spring.threads.virtual.enabled=false (atau tidak di-set).
     */
    @Bean(name = "ioExecutor")
    @ConditionalOnProperty(name = "spring.threads.virtual.enabled", havingValue = "false", matchIfMissing = true)
    public ThreadPoolTaskExecutor platformIoExecutor() {
        var executor = new ThreadPoolTaskExecutor();
        executor.setCorePoolSize(8);
        executor.setMaxPoolSize(32);
        executor.setQueueCapacity(200); // max pool baru dipakai setelah antrian penuh
        executor.setThreadNamePrefix("io-");
        executor.setTaskDecorator(mdcPropagation());
        executor.setWaitForTasksToCompleteOnShutdown(true);
        executor.initialize();
        return executor;
    }

    /**
     * Mode virtual thread: satu virtual thread per task, tanpa pool.
     * Aktif bila spring.threads.virtual.enabled=true (Spring Boot 3.2+, Java 21+).
     */
    @Bean(name = "ioExecutor")
    @ConditionalOnProperty(name = "spring.threads.virtual.enabled", havingValue = "true")
    public SimpleAsyncTaskExecutor virtualIoExecutor() {
        var executor = new SimpleAsyncTaskExecutor("vt-io-");
        executor.setVirtualThreads(true);
        executor.setConcurrencyLimit(1_000); // tetap lindungi downstream dari banjir request
        executor.setTaskDecorator(mdcPropagation());
        return executor;
    }

    /**
     * MDC (dan ThreadLocal lain seperti SecurityContext) TIDAK otomatis ikut
     * pindah ke thread @Async. TaskDecorator menyalinnya secara eksplisit.
     */
    private static TaskDecorator mdcPropagation() {
        return runnable -> {
            Map<String, String> context = MDC.getCopyOfContextMap(); // dibaca di thread pemanggil
            return () -> {
                if (context != null) MDC.setContextMap(context);   // dipasang di thread @Async
                try {
                    runnable.run();
                } finally {
                    MDC.clear();
                }
            };
        };
    }

    /** Hanya dipakai untuk method @Async bertipe void (fire-and-forget). */
    @Override
    public AsyncUncaughtExceptionHandler getAsyncUncaughtExceptionHandler() {
        return (Throwable ex, Method method, Object... params) ->
                log.error("@Async void {} gagal: {}", method.getName(), ex.getMessage());
    }
}
