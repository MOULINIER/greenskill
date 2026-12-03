#:property PublishAot=false
using System.Text;
using System.Diagnostics;

var n = args.Length == 0 ? 4500 : int.Parse(args[0]);
var rentReceipts = Enumerable.Range(1, n)
    .Select(id => $"{id},lease-{id % 1024},{52000 + id % 120000}\n")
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
    var csv = new StringBuilder("receipt,lease,amount_cents\n");
    foreach (var receipt in rentReceipts)
        csv.Append(receipt);
    return DigestCsv(csv.ToString());
}

static long DigestCsv(string csv)
{
    long checksum = 0;
    long row = 17;
    foreach (var character in csv)
    {
        if (character == '\n')
        {
            checksum = unchecked(checksum + row);
            row = 17;
        }
        else
        {
            row = unchecked(row * 31 + character);
        }
    }

    return checksum;
}
