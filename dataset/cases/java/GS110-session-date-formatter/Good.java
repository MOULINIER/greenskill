import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.util.Locale;

public class Good {
    public static void main(String[] args) throws Exception {
        int n = args.length == 0 ? 160000 : Integer.parseInt(args[0]);
        LocalDate[] surfSessions = new LocalDate[n];
        LocalDate first = LocalDate.of(2026, 1, 1);
        for (int i = 0; i < n; i++) {
            surfSessions[i] = first.plusDays(i % 365);
        }


        long[] samples = new long[7];
        long checksum = 0;
        for (int iteration = 0; iteration < 10; iteration++) {
            long start = System.nanoTime();
            checksum = process(surfSessions);
            long elapsed = System.nanoTime() - start;
            if (iteration >= 3) {
                samples[iteration - 3] = elapsed;
            }
        }

        java.util.Arrays.sort(samples);
        System.out.println("checksum=" + Long.toHexString(checksum));
        System.out.println("kernel_ns=" + samples[samples.length / 2]);
    }

    private static long process(LocalDate[] surfSessions) {
        long checksum = 0;
        for (LocalDate date : surfSessions) {
            checksum += SESSION_DATE_FORMAT.format(date).hashCode();
        }
        return checksum;
    }

    private static final DateTimeFormatter SESSION_DATE_FORMAT = DateTimeFormatter.ofPattern("uuuu/MM/dd", Locale.ROOT);
}
