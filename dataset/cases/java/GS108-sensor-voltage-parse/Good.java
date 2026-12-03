public class Good {
    public static void main(String[] args) throws Exception {
        int n = args.length == 0 ? 35000 : Integer.parseInt(args[0]);
        String[] sensorReadings = new String[n];
        for (int i = 0; i < n; i++) {
            sensorReadings[i] = switch (i % 5) {
                case 0 -> "offline";
                case 1 -> "2147483648";
                case 2 -> "70000";
                default -> Integer.toString(3200 + i % 600);
            };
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

    private static long process(String[] sensorReadings) {
        long total = 0;
        for (String field : sensorReadings) {
            int voltage = parseVoltage(field);
            if (voltage >= 0 && voltage <= 65_535) {
                total += voltage;
            }
        }
        return total;
    }

    private static int parseVoltage(String field) {
        if (field.isEmpty()) {
            return -1;
        }

        char first = field.charAt(0);
        int index = first == '+' || first == '-' ? 1 : 0;
        if (index == field.length()) {
            return -1;
        }

        int voltage = 0;
        for (; index < field.length(); index++) {
            int digit = Character.digit(field.charAt(index), 10);
            if (digit < 0) {
                return -1;
            }
            voltage = voltage * 10 + digit;
            if (voltage > 65_535) {
                return -1;
            }
        }
        return first == '-' ? -voltage : voltage;
    }
}
