#:package Microsoft.Data.Sqlite@11.0.0
#:property PublishAot=false
using Microsoft.Data.Sqlite;
using System.Diagnostics;

var n = args.Length == 0 ? 45 : int.Parse(args[0]);
var rentReceipts = Enumerable.Range(1, n)
    .Select(id => (Id: id, Amount: 52000 + id % 120000)).ToArray();
var databasePath = Path.Combine(Path.GetTempPath(), $"receipts-{Guid.NewGuid():N}.sqlite");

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
    try
    {
        var connectionString = new SqliteConnectionStringBuilder { DataSource = databasePath, Pooling = false };
        using var connection = new SqliteConnection(connectionString.ToString());
        connection.Open();
        using (var schema = connection.CreateCommand())
        {
            schema.CommandText = "CREATE TABLE receipts (id INTEGER PRIMARY KEY, amount_cents INTEGER NOT NULL)";
            schema.ExecuteNonQuery();
        }

        using var transaction = connection.BeginTransaction();
        using var insert = connection.CreateCommand();
        insert.Transaction = transaction;
        insert.CommandText = "INSERT INTO receipts (id, amount_cents) VALUES ($id, $amount)";
        var id = insert.Parameters.Add("$id", SqliteType.Integer);
        var amount = insert.Parameters.Add("$amount", SqliteType.Integer);
        insert.Prepare();
        foreach (var receipt in rentReceipts)
        {
            id.Value = receipt.Id;
            amount.Value = receipt.Amount;
            insert.ExecuteNonQuery();
        }

        transaction.Commit();

        using var audit = connection.CreateCommand();
        audit.CommandText = "SELECT COALESCE(SUM(id * amount_cents), 0) FROM receipts";
        return (long)audit.ExecuteScalar()!;
    }
    finally
    {
        File.Delete(databasePath);
    }
}
