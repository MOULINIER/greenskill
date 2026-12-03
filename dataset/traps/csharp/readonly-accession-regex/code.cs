using System.Text.RegularExpressions;

Console.WriteLine(AccessionFeed.CountAccepted(args));

static class AccessionFeed
{
    private static readonly Regex Accession = new(@"\ANAM-[0-9]{6}\z", RegexOptions.CultureInvariant);

    public static int CountAccepted(IEnumerable<string> exhibits)
    {
        var count = 0;
        foreach (var exhibit in exhibits)
        {
            if (Accession.IsMatch(exhibit))
                count++;
        }
        return count;
    }
}
