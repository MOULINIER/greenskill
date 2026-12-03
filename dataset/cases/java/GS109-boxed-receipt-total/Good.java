public class Good {
    public static void main(String[] args) throws Exception {
        int n = args.length == 0 ? 1500000 : Integer.parseInt(args[0]);
        int[] rentReceipts = new int[n];
        for (int i = 0; i < n; i++) {
            rentReceipts[i] = 52_000 + i % 170_000;
        }


        long[] samples = new long[7];
        long checksum = 0;
        for (int iteration = 0; iteration < 10; iteration++) {
            long start = System.nanoTime();
            checksum = process(rentReceipts);
            long elapsed = System.nanoTime() - start;
            if (iteration >= 3) {
                samples[iteration - 3] = elapsed;
            }
        }

        java.util.Arrays.sort(samples);
        System.out.println("checksum=" + Long.toHexString(checksum));
        System.out.println("kernel_ns=" + samples[samples.length / 2]);
    }

    private static long process(int[] rentReceipts) {
        long total = 0L;
        for (int cents : rentReceipts) {
            total += cents;
        }
        return total;
    }
}
