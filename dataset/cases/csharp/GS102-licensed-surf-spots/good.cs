#:property PublishAot=false
using System.Diagnostics;

var n = args.Length == 0 ? 35000 : int.Parse(args[0]);
var licensedSpots = Enumerable.Range(0, n).Select(i => i * 2).ToHashSet();
var surfSessions = Enumerable.Range(0, n).Select(i => (Spot: i, Minutes: 30 + i % 120)).ToArray();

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
    long totalMinutes = 0;
    foreach (var session in surfSessions)
    {
        if (licensedSpots.Contains(session.Spot))
            totalMinutes += session.Minutes;
    }

    return totalMinutes;
}
