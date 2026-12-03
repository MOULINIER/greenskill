using Microsoft.Data.Sqlite;
using Microsoft.EntityFrameworkCore;
using Microsoft.AspNetCore.ResponseCompression;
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
builder.Services.AddSingleton(clock);
builder.Services.AddHttpClient("forecast", client =>
{
    client.BaseAddress = new Uri(provider.Urls.Single());
    client.Timeout = TimeSpan.FromSeconds(5);
});
builder.Services.AddSingleton<ForecastSource>();
builder.Services.AddResponseCompression(options =>
    options.MimeTypes = ResponseCompressionDefaults.MimeTypes.Concat(["text/csv"]));
builder.Services.AddOutputCache();
builder.Services.AddSingleton<SqlCounter>();
builder.Services.AddDbContext<SurfDb>((services, options) => options.UseSqlite(connection.ToString())
    .AddInterceptors(services.GetRequiredService<SqlCounter>()));

var app = builder.Build();
await using (var scope = app.Services.CreateAsyncScope())
{
    await Seed.PopulateAsync(scope.ServiceProvider.GetRequiredService<SurfDb>());
}

app.UseMiddleware<TrafficMiddleware>();
app.UseResponseCompression();
app.UseOutputCache();
app.UseDefaultFiles();
app.UseStaticFiles(new StaticFileOptions
{
    OnPrepareResponse = file => file.Context.Response.Headers.CacheControl = "public, max-age=300"
});
app.MapGet("/health", () => Results.NoContent());
app.MapGet("/__metrics", () => counters.Snapshot());
app.MapPost("/__metrics/reset", () =>
{
    counters.Reset();
    return Results.NoContent();
});
SurfEndpoints.Map(app);
await app.RunAsync();
