using System.Globalization;
using System.Text.RegularExpressions;
using Microsoft.AspNetCore.Http.Features;
using Microsoft.EntityFrameworkCore;

namespace SurfTrack;

internal static partial class SessionImport
{
    internal const string Header =
        "spot_code,surfer_id,date,start,end,bathers,practitioners,fishing,leisure,sail,products,sightings";

    internal static async Task<IResult> Import(HttpContext context, SurfDb db, CancellationToken ct)
    {
        if (context.Features.Get<IHttpMaxRequestBodySizeFeature>() is { IsReadOnly: false } size)
            size.MaxRequestBodySize = 1_048_576;
        using var reader = new StreamReader(context.Request.Body, leaveOpen: true);
        if (await reader.ReadLineAsync(ct) != Header)
            return Results.UnprocessableEntity(new { message = "L’en-tête du fichier ne correspond pas au modèle." });

        var spotIds = await db.Spots.AsNoTracking().ToDictionaryAsync(spot => spot.Code, spot => spot.Id, ct);
        var surferIds = await db.Surfers.Select(surfer => surfer.Id).ToHashSetAsync(ct);
        var rejected = new List<int>();
        var lineNumber = 1;
        var imported = 0;
        while (await reader.ReadLineAsync(ct) is { } line)
        {
            lineNumber++;
            var fields = line.Split(',');
            if (fields.Length != 12 || !SpotCode().IsMatch(fields[0]) ||
                !spotIds.TryGetValue(fields[0], out var spotId) ||
                !TryNumber(fields[1], out var surferId) || !surferIds.Contains(surferId) ||
                !TryNumber(fields[5], out var bathers) || !TryNumber(fields[6], out var practitioners) ||
                !TryNumber(fields[7], out var fishing) || !TryNumber(fields[8], out var leisure) ||
                !TryNumber(fields[9], out var sail))
            {
                rejected.Add(lineNumber);
                continue;
            }

            var draft = new SessionDraft(spotId, surferId, ReadDate(fields[2]), ReadTime(fields[3]),
                ReadTime(fields[4]), bathers, practitioners, fishing, leisure, sail, Kinds(fields[10]), Kinds(fields[11]));
            if (!draft.IsValid())
            {
                rejected.Add(lineNumber);
                continue;
            }

            db.Sessions.Add(draft.Build(spotId, surferId));
            imported++;
        }
        await db.SaveChangesAsync(ct);
        return Results.Ok(new { imported, rejected });
    }

    [GeneratedRegex(@"\AFR[0-9]{3}\z", RegexOptions.CultureInvariant)]
    private static partial Regex SpotCode();

    private static bool TryNumber(string value, out int result) =>
        int.TryParse(value, NumberStyles.Integer, CultureInfo.InvariantCulture, out result);

    private static DateOnly? ReadDate(string value) =>
        DateOnly.TryParseExact(value, "yyyy-MM-dd", CultureInfo.InvariantCulture, DateTimeStyles.None, out var date)
            ? date : null;

    private static TimeOnly? ReadTime(string value) =>
        TimeOnly.TryParseExact(value, "HH:mm", CultureInfo.InvariantCulture, DateTimeStyles.None, out var time)
            ? time : null;

    private static string[] Kinds(string field) => field.Split('|', StringSplitOptions.RemoveEmptyEntries);
}
