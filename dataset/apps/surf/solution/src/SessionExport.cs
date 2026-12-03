using System.Globalization;
using System.Text;
using Microsoft.EntityFrameworkCore;

namespace SurfTrack;

internal static class SessionExport
{
    private const string Header = "id,ville,spot,waterman,date,debut,fin,duree_minutes,baigneurs,pratiquants,"
        + "bateaux_peche,bateaux_plaisance,voiliers,produits,pollutions\r\n";

    internal static IResult Export(DateOnly? from, DateOnly? to, SurfDb db, CancellationToken ct)
    {
        var start = from ?? DateOnly.MinValue;
        var end = to ?? DateOnly.MaxValue;
        if (start > end)
            return SurfEndpoints.InvalidPeriod();

        var sessions = db.Sessions
            .Where(session => session.Date >= start && session.Date <= end)
            .OrderBy(session => session.Id)
            .Select(session => new
            {
                session.Id, session.Spot.City, Spot = session.Spot.Name, Waterman = session.Surfer.Name,
                session.Date, session.Start, session.End, session.DurationMinutes, session.Bathers,
                session.Practitioners, session.FishingBoats, session.LeisureBoats, session.Sailboats,
                Products = db.Products.Where(product => product.SessionId == session.Id)
                    .GroupBy(product => product.SessionId)
                    .Select(group => string.Join("|", group.Select(product => product.Kind))).FirstOrDefault(),
                Sightings = db.Sightings.Where(sighting => sighting.SessionId == session.Id)
                    .GroupBy(sighting => sighting.SessionId)
                    .Select(group => string.Join("|", group.Select(sighting => sighting.Kind))).FirstOrDefault()
            });

        return Results.Stream(async output =>
        {
            await using var csv = new StreamWriter(output, new UTF8Encoding(false), bufferSize: 16_384, leaveOpen: true);
            await csv.WriteAsync(Header.AsMemory(), ct);
            await foreach (var session in sessions.AsAsyncEnumerable().WithCancellation(ct))
            {
                var row = Row(session.Id, session.City, session.Spot, session.Waterman, session.Date,
                    session.Start, session.End, session.DurationMinutes, session.Bathers, session.Practitioners,
                    session.FishingBoats, session.LeisureBoats, session.Sailboats,
                    JoinKinds(session.Products), JoinKinds(session.Sightings));
                await csv.WriteAsync(row.AsMemory(), ct);
            }
        }, "text/csv; charset=utf-8", "surftrack-sessions.csv");
    }

    private static string Row(int id, string city, string spot, string surfer, DateOnly date, TimeOnly start,
        TimeOnly end, int minutes, int bathers, int practitioners, int fishingBoats, int leisureBoats,
        int sailboats, string products, string sightings)
    {
        return string.Create(CultureInfo.InvariantCulture,
            $"{id},{Quote(city)},{Quote(spot)},{Quote(surfer)},{date:yyyy-MM-dd},{start:HH:mm},{end:HH:mm},{minutes},{bathers},{practitioners},{fishingBoats},{leisureBoats},{sailboats},{products},{sightings}\r\n");
    }

    private static string JoinKinds(string? kinds) => kinds is null
        ? string.Empty
        : string.Join('|', kinds.Split('|').Order(StringComparer.Ordinal));

    private static string Quote(string value) => "\"" + value.Replace("\"", "\"\"") + "\"";
}
