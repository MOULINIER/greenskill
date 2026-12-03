#:package Microsoft.Data.Sqlite@11.0.0
#:property PublishAot=false
using Microsoft.Data.Sqlite;
using System.Diagnostics;

var n = args.Length == 0 ? 3500 : int.Parse(args[0]);
using var connection = new SqliteConnection("Data Source=:memory:");
connection.Open();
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
    var leases = new List<int>(n);
    using (var leaseQuery = connection.CreateCommand())
    {
        leaseQuery.CommandText = "SELECT id FROM leases";
        using var rows = leaseQuery.ExecuteReader();
        while (rows.Read())
            leases.Add(rows.GetInt32(0));
    }

    using var receiptQuery = connection.CreateCommand();
    receiptQuery.CommandText = "SELECT amount_cents FROM receipts WHERE lease_id = $id";
    var leaseId = receiptQuery.Parameters.Add("$id", SqliteType.Integer);
    receiptQuery.Prepare();

    long checksum = 0;
    foreach (var lease in leases)
    {
        leaseId.Value = lease;
        using var receipts = receiptQuery.ExecuteReader();
        while (receipts.Read())
            checksum += (long)lease * receipts.GetInt64(0);
    }
    return checksum;
}

void Initialize()
{
    using var fixture = connection.CreateCommand();
    fixture.Parameters.AddWithValue("$size", n);
    fixture.CommandText = """
        CREATE TABLE leases (id INTEGER PRIMARY KEY);
        CREATE TABLE receipts (lease_id INTEGER NOT NULL REFERENCES leases(id), amount_cents INTEGER NOT NULL);
        CREATE INDEX ix_receipts_lease_id ON receipts(lease_id);
        WITH RECURSIVE ids(id) AS (
            SELECT 1 WHERE $size > 0 UNION ALL SELECT id + 1 FROM ids WHERE id < $size
        )
        INSERT INTO leases SELECT id FROM ids;
        INSERT INTO receipts SELECT id, 52000 + id % 120000 FROM leases;
        INSERT INTO receipts SELECT id, 54500 + id % 120000 FROM leases WHERE id % 4 <> 0;
        """;
    fixture.ExecuteNonQuery();
}
