import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.List;

public class Good {
    public static void main(String[] args) throws Exception {
        int n = args.length == 0 ? 27000 : Integer.parseInt(args[0]);
        List<Integer> sensorReadings = new ArrayList<>(n);
        for (int i = 0; i < n; i++) {
            sensorReadings.add(3200 + i % 600);
        }


        long[] samples = new long[7];
        long checksum = 0;
        for (int iteration = 0; iteration < 10; iteration++) {
            long start = System.nanoTime();
            checksum = process(sensorReadings);
            long elapsed = System.nanoTime() - start;
            if (iteration >= 3) {
                samples[iteration - 3] = elapsed;
            }
        }

        java.util.Arrays.sort(samples);
        System.out.println("checksum=" + Long.toHexString(checksum));
        System.out.println("kernel_ns=" + samples[samples.length / 2]);
    }

    private static long process(List<Integer> sensorReadings) {
        ArrayDeque<Integer> pending = new ArrayDeque<>(sensorReadings);
        long checksum = 0;
        long sequence = 0;
        while (!pending.isEmpty()) {
            int sample = pending.removeFirst();
            checksum += ++sequence * sample;
        }
        return checksum;
    }
}
