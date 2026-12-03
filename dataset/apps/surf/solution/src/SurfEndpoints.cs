using Microsoft.EntityFrameworkCore;

namespace SurfTrack;

internal static class SurfEndpoints
{
    internal static void Map(WebApplication app)
    {
        app.MapGet("/api/spots", ListSpots).CacheOutput(policy => policy.Expire(TimeSpan.FromMinutes(5)));
        app.MapGet("/api/surfers", (SurfDb db, CancellationToken ct) =>
            db.Surfers.OrderBy(surfer => surfer.Name).Select(surfer => new SurferItem(surfer.Id, surfer.Name))
                .ToListAsync(ct));
        app.MapGet("/api/forecasts", ListForecasts);
        app.MapGet("/api/sessions", ListSessions);
        app.MapPost("/api/sessions", RecordSession);
        app.MapPost("/api/sessions/import", SessionImport.Import);
        app.MapGet("/api/stats", ListStats);
        app.MapGet("/api/spots/{spotId:int}/survey", SpotSurvey);
        app.MapGet("/api/export", SessionExport.Export);
    }

    private static Task<List<Spot>> ListSpots(SurfDb db, CancellationToken ct) =>
        db.Spots.AsNoTracking().OrderBy(spot => spot.Id).ToListAsync(ct);

    private static async Task<Forecast[]> ListForecasts(SurfDb db, ForecastSource source, CancellationToken ct)
    {
        var spotIds = await db.Spots.OrderBy(spot => spot.Id).Select(spot => spot.Id).ToArrayAsync(ct);
        return await source.GetAsync(spotIds, ct);
    }

    private static async Task<IResult> ListSessions(int? before, int? limit, SurfDb db, CancellationToken ct)
    {
        var pageSize = Math.Clamp(limit ?? 24, 1, 100);
        var sessions = db.Sessions.AsNoTracking();
        if (before is { } cursor)
            sessions = sessions.Where(session => session.Id < cursor);
        var items = await sessions.OrderByDescending(session => session.Id)
            .Select(session => new
            {
                session.Id, session.SpotId, Waterman = session.Surfer.Name,
                session.Date, session.Start, session.End, session.DurationMinutes
            })
            .Take(pageSize + 1).ToListAsync(ct);
        int? next = null;
        if (items.Count > pageSize)
        {
            next = items[pageSize - 1].Id;
            items.RemoveAt(pageSize);
        }
        return Results.Ok(new { items, next });
    }

    private static async Task<IResult> RecordSession(SessionDraft draft, SurfDb db, CancellationToken ct)
    {
        if (!draft.IsValid())
            return Results.ValidationProblem(new Dictionary<string, string[]>
            {
                ["session"] = ["Vérifiez les horaires, les effectifs et les catégories."]
            });

        var spot = await db.Spots.AsNoTracking().SingleOrDefaultAsync(spot => spot.Id == draft.SpotId, ct);
        var surfer = await db.Surfers.AsNoTracking().SingleOrDefaultAsync(surfer => surfer.Id == draft.SurferId, ct);
        if (spot is null || surfer is null)
            return Results.ValidationProblem(new Dictionary<string, string[]>
            {
                ["session"] = ["Le spot ou le waterman est inconnu."]
            });

        var session = draft.Build(spot.Id, surfer.Id);
        db.Sessions.Add(session);
        await db.SaveChangesAsync(ct);
        return Results.Json(new
        {
            session.Id, spot.City, Spot = spot.Name, Waterman = surfer.Name,
            session.Date, session.Start, session.End, session.DurationMinutes
        }, statusCode: StatusCodes.Status201Created);
    }

    private static async Task<IResult> ListStats(DateOnly? from, DateOnly? to, SurfDb db, CancellationToken ct)
    {
        var start = from ?? DateOnly.MinValue;
        var end = to ?? DateOnly.MaxValue;
        if (start > end)
            return InvalidPeriod();

        var spotIds = await db.Spots.OrderBy(spot => spot.Id).Select(spot => spot.Id).ToListAsync(ct);
        var totals = await db.Sessions.Where(session => session.Date >= start && session.Date <= end)
            .GroupBy(session => session.SpotId)
            .Select(group => new
            {
                SpotId = group.Key,
                Visits = new Attendance(group.LongCount(), group.Sum(session => (long)session.Bathers),
                    group.Sum(session => (long)session.Practitioners), group.Sum(session => (long)session.FishingBoats),
                    group.Sum(session => (long)session.LeisureBoats), group.Sum(session => (long)session.Sailboats))
            })
            .ToDictionaryAsync(entry => entry.SpotId, entry => entry.Visits, ct);
        var rows = spotIds.Select(spotId => new { SpotId = spotId, Visits = totals.GetValueOrDefault(spotId) });
        return Results.Ok(rows);
    }

    private static async Task<IResult> SpotSurvey(int spotId, DateOnly? from, DateOnly? to, SurfDb db,
        CancellationToken ct)
    {
        var start = from ?? DateOnly.MinValue;
        var end = to ?? DateOnly.MaxValue;
        if (start > end)
            return InvalidPeriod();
        if (!await db.Spots.AnyAsync(spot => spot.Id == spotId, ct))
            return Results.NotFound();

        var sessions = db.Sessions.Where(session => session.SpotId == spotId && session.Date >= start && session.Date <= end);
        var ids = sessions.Select(session => session.Id);
        var totals = sessions.GroupBy(session => session.SpotId)
            .Select(group => new { Category = "session", Kind = "", Count = group.Count() });
        var products = db.Products.Where(product => ids.Contains(product.SessionId)).GroupBy(product => product.Kind)
            .Select(group => new { Category = "product", Kind = group.Key, Count = group.Count() });
        var sightings = db.Sightings.Where(sighting => ids.Contains(sighting.SessionId)).GroupBy(sighting => sighting.Kind)
            .Select(group => new { Category = "sighting", Kind = group.Key, Count = group.Count() });
        var counts = await totals.Concat(products).Concat(sightings).ToListAsync(ct);

        return Results.Ok(new
        {
            SpotId = spotId,
            Sessions = counts.SingleOrDefault(row => row.Category == "session")?.Count ?? 0,
            Products = counts.Where(row => row.Category == "product").ToDictionary(row => row.Kind, row => row.Count),
            Sightings = counts.Where(row => row.Category == "sighting").ToDictionary(row => row.Kind, row => row.Count)
        });
    }

    internal static IResult InvalidPeriod() =>
        Results.ValidationProblem(new Dictionary<string, string[]>
        {
            ["from"] = ["La date de début doit précéder la date de fin."]
        });

    private sealed record SurferItem(int Id, string Name);

    private readonly record struct Attendance(long Sessions, long Bathers, long Practitioners, long FishingBoats,
        long LeisureBoats, long Sailboats);
}
