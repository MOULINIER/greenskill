#:package Microsoft.EntityFrameworkCore.Sqlite@10.0.15
using Microsoft.EntityFrameworkCore;

public sealed class ReceiptReport(DbContext ledger)
{
    public List<Receipt> LoadOutstanding()
    {
        return ledger.Set<Receipt>()
            .AsNoTracking()
            .Where(receipt => receipt.IsOutstanding)
            .ToList();
    }
}

public sealed class Receipt
{
    public int Id { get; set; }
    public bool IsOutstanding { get; set; }
}
