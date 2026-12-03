#:package Microsoft.EntityFrameworkCore.Sqlite@10.0.15
#:property PublishAot=false
using Microsoft.Data.Sqlite;
using Microsoft.EntityFrameworkCore;
using System.Diagnostics;

var n = args.Length == 0 ? 1300 : int.Parse(args[0]);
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
    var leases = context.Leases.AsNoTracking().ToList();

    long total = 0;
    foreach (var lease in leases)
    {
        var receipts = context.Receipts.AsNoTracking().Where(receipt => receipt.LeaseId == lease.Id).ToList();
        foreach (var receipt in receipts)
            total += (long)lease.Id * receipt.AmountCents;
    }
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
        INSERT INTO Leases (Id) SELECT id FROM ids;
        INSERT INTO Receipts (LeaseId, AmountCents) SELECT Id, 52000 + Id % 120000 FROM Leases;
        INSERT INTO Receipts (LeaseId, AmountCents) SELECT Id, 54500 + Id % 120000 FROM Leases WHERE Id % 4 <> 0;
        """);
}

sealed class PropertyLedger(DbContextOptions<PropertyLedger> options) : DbContext(options)
{
    public DbSet<Lease> Leases => Set<Lease>();
    public DbSet<Receipt> Receipts => Set<Receipt>();
}

sealed class Lease
{
    public int Id { get; set; }
    public List<Receipt> Receipts { get; } = [];
}

sealed class Receipt
{
    public int Id { get; set; }
    public int LeaseId { get; set; }
    public int AmountCents { get; set; }
}
