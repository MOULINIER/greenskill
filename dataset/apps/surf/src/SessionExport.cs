using System.Globalization;
using System.Text;
using Microsoft.EntityFrameworkCore;

namespace SurfTrack;

internal static class SessionExport
{
    private const string Header = "id,ville,spot,waterman,date,debut,fin,duree_minutes,baigneurs,pratiquants,"
        + "bateaux_peche,bateaux_plaisance,voiliers,produits,pollutions\r\n";

    internal static async Task<IResult> Export(DateOnly? from, DateOnly? to, SurfDb db, CancellationToken ct)
    {
        var start = from ?? DateOnly.MinValue;
        var end = to ?? DateOnly.MaxValue;
        if (start > end)
            return SurfEndpoints.InvalidPeriod();

        var sessions = await db.Sessions.AsNoTracking().Include(session => session.Surfer)
            .Where(session => session.Date >= start && session.Date <= end)
            .OrderBy(session => session.Id).ToListAsync(ct);

        var csv = Header;
        foreach (var session in sessions)
        {
            var spot = await db.Spots.AsNoTracking().SingleAsync(spot => spot.Id == session.SpotId, ct);
            var products = await db.Products.Where(product => product.SessionId == session.Id)
                .Select(product => product.Kind).ToListAsync(ct);
            var sightings = await db.Sightings.Where(sighting => sighting.SessionId == session.Id)
                .Select(sighting => sighting.Kind).ToListAsync(ct);
            csv += Row(session.Id, spot.City, spot.Name, session.Surfer.Name, session.Date, session.Start, session.End,
                session.DurationMinutes, session.Bathers, session.Practitioners, session.FishingBoats,
                session.LeisureBoats, session.Sailboats, JoinKinds(products), JoinKinds(sightings));
        }

        return Results.File(Encoding.UTF8.GetBytes(csv), "text/csv; charset=utf-8", "surftrack-sessions.csv");
    }

    private static string Row(int id, string city, string spot, string surfer, DateOnly date, TimeOnly start,
        TimeOnly end, int minutes, int bathers, int practitioners, int fishingBoats, int leisureBoats,
        int sailboats, string products, string sightings)
    {
        return string.Create(CultureInfo.InvariantCulture,
            $"{id},{Quote(city)},{Quote(spot)},{Quote(surfer)},{date:yyyy-MM-dd},{start:HH:mm},{end:HH:mm},{minutes},{bathers},{practitioners},{fishingBoats},{leisureBoats},{sailboats},{products},{sightings}\r\n");
    }

    private static string JoinKinds(IEnumerable<string> kinds) => string.Join('|', kinds.Order(StringComparer.Ordinal));

    private static string Quote(string value) => "\"" + value.Replace("\"", "\"\"") + "\"";
}
