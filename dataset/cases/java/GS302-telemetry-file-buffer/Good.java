import java.io.BufferedOutputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.nio.file.Files;
import java.nio.file.Path;

public class Good {
    public static void main(String[] args) throws Exception {
        int n = args.length == 0 ? 35000 : Integer.parseInt(args[0]);
        byte[] sensorReadings = new byte[n];
        for (int i = 0; i < n; i++) {
            sensorReadings[i] = (byte) (13 * i);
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

    private static long process(byte[] sensorReadings) throws IOException {
        Path tracePath = Files.createTempFile("telemetry-", ".bin");
        try {
            try (OutputStream stream = new BufferedOutputStream(new FileOutputStream(tracePath.toFile()))) {
                for (byte sample : sensorReadings) {
                    stream.write(sample);
                }
            }
            long checksum = 0;
            for (byte sample : Files.readAllBytes(tracePath)) {
                checksum += Byte.toUnsignedInt(sample);
            }
            return checksum;
        } finally {
            Files.delete(tracePath);
        }
    }
}
