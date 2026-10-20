import java.util.stream.IntStream;

/**
 * Parallel Stream / ForkJoinPool untuk pekerjaan CPU-bound.
 * Data dipecah (split) menjadi beberapa bagian, dikerjakan di beberapa core
 * oleh ForkJoinPool.commonPool(), lalu digabung (combine). Cocok untuk komputasi,
 * TIDAK cocok untuk I/O blocking karena ukuran pool ≈ jumlah core.
 *
 *   java ParallelStreamExample.java
 */
public class ParallelStreamExample {

    static final int LIMIT = 8_000_000;

    static boolean isPrime(int n) {
        if (n < 2) return false;
        if (n % 2 == 0) return n == 2;
        for (int i = 3; (long) i * i <= n; i += 2) {
            if (n % i == 0) return false;
        }
        return true;
    }

    static long measure(String label, boolean parallel) {
        long t0 = System.nanoTime();
        IntStream range = IntStream.range(0, LIMIT);
        long count = (parallel ? range.parallel() : range).filter(ParallelStreamExample::isPrime).count();
        long ms = (System.nanoTime() - t0) / 1_000_000;
        System.out.printf("%-12s prima=%d  waktu=%dms%n", label, count, ms);
        return ms;
    }

    public static void main(String[] args) {
        int cores = Runtime.getRuntime().availableProcessors();
        System.out.println("availableProcessors = " + cores);
        System.out.println("commonPool parallelism = " + java.util.concurrent.ForkJoinPool.getCommonPoolParallelism());

        // Pemanasan agar JIT compiler sempat mengoptimasi isPrime().
        measure("warm-up", false);

        long seq = measure("sequential", false);
        long par = measure("parallel", true);
        System.out.printf("speedup = %.2fx%n", (double) seq / par);
    }
}
