#:property PublishAot=false
using System.Diagnostics;

var n = args.Length == 0 ? 1000000 : int.Parse(args[0]);
var surfSessions = Enumerable.Range(0, n).Select(i => (Spot: i % 170, Minutes: 20 + i % 150)).ToArray();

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
    var reportRows = surfSessions.Where(session => session.Minutes >= 40)
        .Select(session => session.Minutes * (session.Spot + 1L)).ToList();

    long total = 0;
    foreach (var row in reportRows)
        total += row;
    return total;
}
