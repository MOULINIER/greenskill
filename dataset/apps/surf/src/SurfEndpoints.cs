using Microsoft.EntityFrameworkCore;

namespace SurfTrack;

internal static class SurfEndpoints
{
    internal static void Map(WebApplication app)
    {
        app.MapGet("/api/spots", ListSpots);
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
        db.Spots.OrderBy(spot => spot.Id).ToListAsync(ct);

    private static async Task<List<Forecast>> ListForecasts(SurfDb db, ForecastSource source, CancellationToken ct)
    {
        var spotIds = await db.Spots.OrderBy(spot => spot.Id).Select(spot => spot.Id).ToArrayAsync(ct);
        var hour = source.Hour;
        var forecasts = new List<Forecast>(spotIds.Length);
        foreach (var spotId in spotIds)
        {
            var forecast = await source.GetAsync(spotId, hour, ct);
            forecasts.Add(forecast);
        }
        return forecasts;
    }

    private static async Task<IResult> ListSessions(int? before, int? limit, SurfDb db, CancellationToken ct)
    {
        var pageSize = Math.Clamp(limit ?? 24, 1, 100);
        var sessions = await db.Sessions.AsNoTracking().Include(session => session.Surfer)
            .Where(session => before == null || session.Id < before)
            .OrderByDescending(session => session.Id).ToListAsync(ct);
        var items = sessions.Select(session => new
        {
            session.Id, session.SpotId, Waterman = session.Surfer.Name, session.SurferId,
            session.Date, session.Start, session.End, session.DurationMinutes,
            session.Bathers, session.Practitioners, session.FishingBoats, session.LeisureBoats, session.Sailboats
        });
        int? next = sessions.Count > pageSize ? sessions[pageSize - 1].Id : null;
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

        var spots = await db.Spots.AsNoTracking().OrderBy(spot => spot.Id).ToListAsync(ct);
        var sessions = await db.Sessions.AsNoTracking().ToListAsync(ct);
        var period = sessions.Where(session => session.Date >= start && session.Date <= end).ToArray();
        var rows = new List<object>(spots.Count);
        foreach (var spot in spots)
        {
            var visits = new Attendance();
            foreach (var session in period)
                if (session.SpotId == spot.Id)
                    visits = visits.Add(session);
            rows.Add(new { SpotId = spot.Id, Visits = visits });
        }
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

        var sessions = await db.Sessions.AsNoTracking()
            .Where(session => session.SpotId == spotId && session.Date >= start && session.Date <= end)
            .Include(session => session.Products).Include(session => session.Sightings)
            .ToListAsync(ct);

        return Results.Ok(new
        {
            SpotId = spotId,
            Sessions = sessions.Count,
            Products = sessions.SelectMany(session => session.Products).GroupBy(product => product.Kind)
                .ToDictionary(group => group.Key, group => group.Count()),
            Sightings = sessions.SelectMany(session => session.Sightings).GroupBy(sighting => sighting.Kind)
                .ToDictionary(group => group.Key, group => group.Count())
        });
    }

    internal static IResult InvalidPeriod() =>
        Results.ValidationProblem(new Dictionary<string, string[]>
        {
            ["from"] = ["La date de début doit précéder la date de fin."]
        });

    private sealed record SurferItem(int Id, string Name);

    private readonly record struct Attendance(long Sessions, long Bathers, long Practitioners, long FishingBoats,
        long LeisureBoats, long Sailboats)
    {
        internal Attendance Add(Session session) =>
            new(Sessions + 1, Bathers + session.Bathers, Practitioners + session.Practitioners,
                FishingBoats + session.FishingBoats, LeisureBoats + session.LeisureBoats, Sailboats + session.Sailboats);
    }
}
