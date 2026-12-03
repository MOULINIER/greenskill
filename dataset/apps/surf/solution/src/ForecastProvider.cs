using System.Net;

namespace SurfTrack;

internal sealed record Forecast(int SpotId, DateTimeOffset IssuedAt, decimal SwellMetres, int SwellPeriodSeconds,
    string Weather, int WindKilometresPerHour, int AirTemperature, decimal TideMetres, string Tide,
    DateTimeOffset NextHighTide);

internal sealed class ForecastClock(DateTimeOffset? scenarioTime)
{
    internal DateTimeOffset Hour => DateTimeOffset.FromUnixTimeSeconds(
        (scenarioTime ?? DateTimeOffset.UtcNow).ToUnixTimeSeconds() / 3600 * 3600);
}

internal static class ForecastProvider
{
    internal static async Task<WebApplication> StartAsync(TrafficCounters counters)
    {
        var builder = WebApplication.CreateSlimBuilder();
        builder.Logging.ClearProviders();
        builder.WebHost.ConfigureKestrel(server => server.Listen(IPAddress.Loopback, 0));
        var provider = builder.Build();
        provider.MapGet("/forecasts", async (int[] spotId, long hour, CancellationToken ct) =>
        {
            counters.RecordHttpCall();
            await Task.Delay(TimeSpan.FromMilliseconds(8), ct);
            return spotId.Select(id => At(id, hour));
        });
        await provider.StartAsync();
        return provider;
    }

    private static Forecast At(int spotId, long hour)
    {
        var issuedAt = DateTimeOffset.FromUnixTimeSeconds(hour);
        var sea = (int)(hour / 3600 % 96) + 17 * spotId;
        var tide = sea % 12;
        var weather = (sea % 4) switch
        {
            0 => "Éclaircies",
            1 => "Couvert",
            2 => "Averses",
            _ => "Ensoleillé"
        };
        return new Forecast(spotId, issuedAt, (6 + sea % 23) / 10m, 7 + sea % 9,
            weather, 6 + sea % 29, 10 + sea % 12, (8 + 5 * Math.Min(tide, 12 - tide)) / 10m,
            tide < 6 ? "Montante" : "Descendante", issuedAt.AddHours(tide < 6 ? 6 - tide : 18 - tide));
    }
}
