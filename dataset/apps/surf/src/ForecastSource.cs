namespace SurfTrack;

internal sealed class ForecastSource(Uri provider, ForecastClock clock)
{
    internal DateTimeOffset Hour => clock.Hour;

    internal async Task<Forecast> GetAsync(int spotId, DateTimeOffset hour, CancellationToken ct)
    {
        using var client = new HttpClient { BaseAddress = provider, Timeout = TimeSpan.FromSeconds(5) };
        return await client.GetFromJsonAsync<Forecast>($"/forecast/{spotId}?hour={hour.ToUnixTimeSeconds()}", ct)
            ?? throw new HttpRequestException("Prévision indisponible.");
    }
}
