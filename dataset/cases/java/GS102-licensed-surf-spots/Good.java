import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

public class Good {
    public static void main(String[] args) throws Exception {
        int n = args.length == 0 ? 12000 : Integer.parseInt(args[0]);
        List<Integer> licensedSpots = new ArrayList<>(n);
        Integer[] surfSessions = new Integer[n];
        for (int i = 0; i < n; i++) {
            licensedSpots.add(i * 2);
            surfSessions[i] = i;
        }


        long[] samples = new long[7];
        long checksum = 0;
        for (int iteration = 0; iteration < 10; iteration++) {
            long start = System.nanoTime();
            checksum = process(licensedSpots, surfSessions);
            long elapsed = System.nanoTime() - start;
            if (iteration >= 3) {
                samples[iteration - 3] = elapsed;
            }
        }

        java.util.Arrays.sort(samples);
        System.out.println("checksum=" + Long.toHexString(checksum));
        System.out.println("kernel_ns=" + samples[samples.length / 2]);
    }

    private static long process(List<Integer> licensedSpots, Integer[] surfSessions) {
        Set<Integer> spotIndex = new HashSet<>(licensedSpots);
        long checksum = 0;
        for (Integer spot : surfSessions) {
            if (spotIndex.contains(spot)) {
                checksum += spot + 1L;
            }
        }
        return checksum;
    }
}
