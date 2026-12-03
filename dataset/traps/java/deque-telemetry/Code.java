import java.util.ArrayDeque;
import java.util.List;

public class Code {
    public static void main(String[] args) {
        var pending = new ArrayDeque<>(List.of(3300, 3210, 3380));
        while (!pending.isEmpty()) {
            System.out.println(pending.removeFirst());
        }
    }
}
