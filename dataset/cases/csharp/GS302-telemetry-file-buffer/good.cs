#:property PublishAot=false
using System.Diagnostics;

var n = args.Length == 0 ? 35000 : int.Parse(args[0]);
var sensorReadings = Enumerable.Range(0, n).Select(i => (byte)(13 * i)).ToArray();
var tracePath = Path.Combine(Path.GetTempPath(), $"telemetry-{Guid.NewGuid():N}.bin");

var samples = new long[7];
long checksum = 0;
for (var iteration = 0; iteration < 10; iteration++)
{
    var start = Stopwatch.GetTimestamp();
    checksum = Process();
    if (iteration >= 3)
        samples[iteration - 3] = (long)Stopwatch.GetElapsedTime(start).TotalNanoseconds;
}

Array.Sort(samples);
Console.WriteLine($"checksum={checksum:x}");
Console.WriteLine($"kernel_ns={samples[samples.Length / 2]}");

long Process()
{
    try
    {
        using (var stream = new FileStream(tracePath, FileMode.Create, FileAccess.Write, FileShare.None, bufferSize: 65536))
        {
            foreach (var sample in sensorReadings)
                stream.WriteByte(sample);
        }

        long checksum = 0;
        foreach (var sample in File.ReadAllBytes(tracePath))
            checksum += sample;
        return checksum;
    }
    finally
    {
        File.Delete(tracePath);
    }
}
