#:property PublishAot=false
using System.Text.RegularExpressions;
using System.Diagnostics;

var n = args.Length == 0 ? 30000 : int.Parse(args[0]);
var exhibitCodes = Enumerable.Range(0, n)
    .Select(i => i % 3 == 0 ? $"draft-{i:D6}" : $"NAM-{i % 1000000:D6}")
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
    long accepted = 0;
    foreach (var code in exhibitCodes)
    {
        if (AccessionCode.Rule.IsMatch(code))
            accepted++;
    }

    return accepted;
}

static class AccessionCode
{
    internal static readonly Regex Rule = new(@"\ANAM-[0-9]{6}\z", RegexOptions.CultureInvariant);
}
