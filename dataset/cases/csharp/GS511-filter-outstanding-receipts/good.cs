#:package Microsoft.EntityFrameworkCore.Sqlite@10.0.15
#:property PublishAot=false
using Microsoft.Data.Sqlite;
using Microsoft.EntityFrameworkCore;
using System.Diagnostics;

var n = args.Length == 0 ? 45000 : int.Parse(args[0]);
using var connection = new SqliteConnection("Data Source=:memory:");
connection.Open();
var database = new DbContextOptionsBuilder<PropertyLedger>().UseSqlite(connection).Options;
Initialize();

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
    using var context = new PropertyLedger(database);
    var receipts = context.Receipts.AsNoTracking().Where(receipt => receipt.IsOutstanding).ToList();

    long total = 0;
    foreach (var receipt in receipts)
        total += (long)receipt.LeaseId * receipt.AmountCents;
    return total;
}

void Initialize()
{
    using var context = new PropertyLedger(database);
    context.Database.EnsureCreated();
    context.Database.ExecuteSqlInterpolated($"""
        WITH RECURSIVE ids(id) AS (
            SELECT 1 WHERE {n} > 0 UNION ALL SELECT id + 1 FROM ids WHERE id < {n}
        )
        INSERT INTO Receipts (Id, LeaseId, AmountCents, IsOutstanding)
        SELECT id, (id - 1) / 3 + 1, 52000 + id % 120000, id % 11 = 0 FROM ids
        """);
}

sealed class PropertyLedger(DbContextOptions<PropertyLedger> options) : DbContext(options)
{
    public DbSet<Receipt> Receipts => Set<Receipt>();
}

sealed class Receipt
{
    public int Id { get; set; }
    public int LeaseId { get; set; }
    public int AmountCents { get; set; }
    public bool IsOutstanding { get; set; }
}
