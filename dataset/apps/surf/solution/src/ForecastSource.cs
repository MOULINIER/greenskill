namespace SurfTrack;

internal sealed class ForecastSource(IHttpClientFactory clients, ForecastClock clock) : IDisposable
{
    private readonly SemaphoreSlim refresh = new(1);
    private ForecastEdition? current;

    internal async Task<Forecast[]> GetAsync(int[] spotIds, CancellationToken ct)
    {
        if (Volatile.Read(ref current) is { } cached && cached.Hour == clock.Hour &&
            cached.SpotIds.AsSpan().SequenceEqual(spotIds))
            return cached.Items;

        await refresh.WaitAsync(ct);
        try
        {
            var hour = clock.Hour;
            if (current is { } edition && edition.Hour == hour && edition.SpotIds.AsSpan().SequenceEqual(spotIds))
                return edition.Items;

            var spots = string.Join("&", spotIds.Select(id => $"spotId={id}"));
            using var client = clients.CreateClient("forecast");
            var items = await client.GetFromJsonAsync<Forecast[]>($"/forecasts?hour={hour.ToUnixTimeSeconds()}&{spots}", ct)
                ?? throw new HttpRequestException("Prévision indisponible.");
            Volatile.Write(ref current, new ForecastEdition(hour, spotIds, items));
            return items;
        }
        finally
        {
            refresh.Release();
        }
    }

    public void Dispose() => refresh.Dispose();

    private sealed record ForecastEdition(DateTimeOffset Hour, int[] SpotIds, Forecast[] Items);
}
