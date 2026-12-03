using Microsoft.Data.Sqlite;
using Microsoft.EntityFrameworkCore;
using SurfTrack;

var builder = WebApplication.CreateBuilder(args);
if (builder.Configuration["port"] is { } port)
    builder.WebHost.UseUrls($"http://127.0.0.1:{port}");
else if (string.IsNullOrEmpty(builder.Configuration["urls"]))
    builder.WebHost.UseUrls("http://127.0.0.1:8103");

var database = builder.Configuration["Surf:Database"] ?? "surftrack.sqlite3";
var connection = new SqliteConnectionStringBuilder { DataSource = database };
var counters = new TrafficCounters();
var clock = new ForecastClock(builder.Configuration.GetValue<DateTimeOffset?>("Surf:ForecastAt"));
await using var provider = await ForecastProvider.StartAsync(counters);
builder.Logging.AddFilter("Microsoft.EntityFrameworkCore.Database.Command", LogLevel.Warning);
builder.Services.AddSingleton(counters);
builder.Services.AddSingleton(new ForecastSource(new Uri(provider.Urls.Single()), clock));
builder.Services.AddSingleton<SqlCounter>();
builder.Services.AddDbContext<SurfDb>((services, options) => options.UseSqlite(connection.ToString())
    .AddInterceptors(services.GetRequiredService<SqlCounter>()));

var app = builder.Build();
await using (var scope = app.Services.CreateAsyncScope())
{
    await Seed.PopulateAsync(scope.ServiceProvider.GetRequiredService<SurfDb>());
}

app.UseMiddleware<TrafficMiddleware>();
app.UseDefaultFiles();
app.UseStaticFiles();
app.MapGet("/health", () => Results.NoContent());
app.MapGet("/__metrics", () => counters.Snapshot());
app.MapPost("/__metrics/reset", () =>
{
    counters.Reset();
    return Results.NoContent();
});
SurfEndpoints.Map(app);
await app.RunAsync();
