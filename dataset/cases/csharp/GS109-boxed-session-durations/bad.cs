#:property PublishAot=false
using System.Collections;
using System.Diagnostics;

var n = args.Length == 0 ? 1000000 : int.Parse(args[0]);
var surfSessions = Enumerable.Range(0, n).Select(i => 20 + i % 120).ToArray();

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
    var sessionDurations = new ArrayList(n);
    foreach (var sample in surfSessions)
        sessionDurations.Add(sample);

    long total = 0;
    foreach (int minutes in sessionDurations)
        total += minutes;
    return total;
}
