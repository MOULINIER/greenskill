import java.util.regex.Pattern;

public class Good {
    public static void main(String[] args) throws Exception {
        int n = args.length == 0 ? 120000 : Integer.parseInt(args[0]);
        String[] exhibitCodes = new String[n];
        for (int i = 0; i < n; i++) {
            exhibitCodes[i] = (i % 3 == 0 ? "draft-" : "NAM-") + (100_000 + i % 900_000);
        }


        long[] samples = new long[7];
        long checksum = 0;
        for (int iteration = 0; iteration < 10; iteration++) {
            long start = System.nanoTime();
            checksum = process(exhibitCodes);
            long elapsed = System.nanoTime() - start;
            if (iteration >= 3) {
                samples[iteration - 3] = elapsed;
            }
        }

        java.util.Arrays.sort(samples);
        System.out.println("checksum=" + Long.toHexString(checksum));
        System.out.println("kernel_ns=" + samples[samples.length / 2]);
    }

    private static long process(String[] exhibitCodes) {
        long accepted = 0;
        for (String code : exhibitCodes) {
            if (ACCESSION_CODE.matcher(code).matches()) {
                accepted++;
            }
        }
        return accepted;
    }

    private static final Pattern ACCESSION_CODE = Pattern.compile("NAM-[0-9]{6}");
}
