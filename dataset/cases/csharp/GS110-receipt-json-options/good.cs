#:property PublishAot=false
using System.Text.Json;
using System.Diagnostics;

var n = args.Length == 0 ? 40000 : int.Parse(args[0]);
var rentReceipts = Enumerable.Range(1, n)
    .Select(i => new RentReceipt(i, $"L-{i % 800}", 52000 + i % 150000))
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
    long checksum = 0;
    foreach (var receipt in rentReceipts)
        checksum = unchecked(checksum + Digest(JsonSerializer.Serialize(receipt, ReceiptJson.Options)));
    return checksum;
}

static long Digest(string document)
{
    long hash = 17;
    foreach (var character in document)
        hash = unchecked(hash * 31 + character);
    return hash;
}

record RentReceipt(int ReceiptId, string Lease, int AmountCents);

static class ReceiptJson
{
    internal static readonly JsonSerializerOptions Options = new() { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };
}
