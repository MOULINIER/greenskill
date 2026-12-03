#:property PublishAot=false
using System.Diagnostics;

var n = args.Length == 0 ? 1000000 : int.Parse(args[0]);
var rentAmounts = Enumerable.Range(0, n).Select(i => 48000L + i % 120000).ToArray();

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
    var receivableCents = new List<long>(rentAmounts.Length);
    foreach (var rent in rentAmounts)
        receivableCents.Add(rent + rent / 20);

    long total = 0;
    foreach (var amount in receivableCents)
        total += amount;
    return total;
}
