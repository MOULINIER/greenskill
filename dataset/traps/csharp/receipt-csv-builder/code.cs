using System.Text;

Console.WriteLine(ExportReceipts(["81,70000", "82,62000"]));

static string ExportReceipts(IEnumerable<string> rentReceipts)
{
    var csv = new StringBuilder("receipt,amount_cents\n");
    foreach (var receipt in rentReceipts)
        csv.Append(receipt).Append('\n');
    return csv.ToString();
}
