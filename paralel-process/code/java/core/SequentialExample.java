import java.util.List;

/**
 * Baseline: memanggil empat service secara berurutan.
 * Total latency = 300 + 200 + 400 + 250 = ±1150ms.
 *
 *   java SequentialExample.java
 */
public class SequentialExample {

    public static void main(String[] args) {
        long t0 = System.currentTimeMillis();

        Sim.Book book = Sim.getBook("B-001");
        Sim.Stock stock = Sim.getStock("B-001");
        List<Sim.Review> reviews = Sim.getReviews("B-001");
        Sim.Promo promo = Sim.getPromo("B-001");

        var detail = new Sim.BookDetail(book, stock, reviews, promo);
        System.out.println("\nHasil : " + detail);
        System.out.println("Total : " + (System.currentTimeMillis() - t0) + "ms (sequential)");
    }
}
