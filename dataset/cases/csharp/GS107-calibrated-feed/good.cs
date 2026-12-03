#:property PublishAot=false
using System.Diagnostics;

var n = args.Length == 0 ? 500000 : int.Parse(args[0]);
var sensorReadings = Enumerable.Range(0, n)
    .Select(i => (Channel: i % 12, Voltage: 3200 + i % 600))
    .ToArray();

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
    var calibratedReadings = Calibrate().ToArray();

    long total = 0;
    foreach (var reading in calibratedReadings)
        total += reading;
    long peak = calibratedReadings.DefaultIfEmpty().Max();
    return unchecked(total * 31 + peak);
}

IEnumerable<long> Calibrate()
{
    foreach (var reading in sensorReadings)
    {
        long corrected = reading.Voltage;
        for (var stage = 0; stage < 16; stage++)
            corrected = (corrected * (1031 + reading.Channel) + stage * 7) % 1000003;
        if (corrected >= 500000)
            yield return corrected;
    }
}
