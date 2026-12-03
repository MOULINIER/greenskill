public class Good {
    public static void main(String[] args) throws Exception {
        int n = args.length == 0 ? 3500 : Integer.parseInt(args[0]);
        String[] surfSessions = new String[n];
        for (int i = 0; i < n; i++) {
            surfSessions[i] = i + ",spot-" + (i % 150) + "," + (20 + i % 120) + "\n";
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

    private static long process(String[] surfSessions) {
        StringBuilder csv = new StringBuilder("session,spot,minutes\n");
        for (String session : surfSessions) {
            csv.append(session);
        }
        return digest(csv.toString());
    }

    private static long digest(String csv) {
        long checksum = 0;
        long row = 17;
        for (int i = 0; i < csv.length(); i++) {
            char character = csv.charAt(i);
            if (character == '\n') {
                checksum += row;
                row = 17;
            } else {
                row = row * 31 + character;
            }
        }
        return checksum;
    }
}
