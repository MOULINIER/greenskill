#:property PublishAot=false
using System.Globalization;
using System.Diagnostics;

var n = args.Length == 0 ? 35000 : int.Parse(args[0]);
var sensorReadings = Enumerable.Range(0, n).Select(i => (i % 4) switch
{
    0 => "offline",
    1 => "2147483648",
    _ => (3200 + i % 600).ToString(CultureInfo.InvariantCulture)
}).ToArray();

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
    long total = 0;
    foreach (var field in sensorReadings)
    {
        try
        {
            total += int.Parse(field, CultureInfo.InvariantCulture);
        }
        catch (FormatException)
        {
        }
        catch (OverflowException)
        {
        }
    }
    return total;
}
