using Microsoft.EntityFrameworkCore;

namespace SurfTrack;

public sealed class SurfDb(DbContextOptions<SurfDb> options) : DbContext(options)
{
    public DbSet<Spot> Spots => Set<Spot>();
    public DbSet<Surfer> Surfers => Set<Surfer>();
    public DbSet<Session> Sessions => Set<Session>();
    public DbSet<ProductUse> Products => Set<ProductUse>();
    public DbSet<PollutionSighting> Sightings => Set<PollutionSighting>();

    protected override void OnModelCreating(ModelBuilder model)
    {
        model.Entity<Spot>().HasIndex(spot => spot.Code).IsUnique();
        model.Entity<Session>().HasIndex(session => session.Date);
        model.Entity<Session>().HasIndex(session => new { session.SpotId, session.Date });
        model.Entity<ProductUse>().HasKey(product => new { product.SessionId, product.Kind });
        model.Entity<PollutionSighting>().HasKey(sighting => new { sighting.SessionId, sighting.Kind });
    }
}

public sealed record Spot(int Id, string Code, string City, string Name, string Coast);
public sealed record Surfer(int Id, string Name);

public sealed class Session
{
    public int Id { get; set; }
    public int SpotId { get; init; }
    public int SurferId { get; init; }
    public DateOnly Date { get; init; }
    public TimeOnly Start { get; init; }
    public TimeOnly End { get; init; }
    public int DurationMinutes { get; init; }
    public int Bathers { get; init; }
    public int Practitioners { get; init; }
    public int FishingBoats { get; init; }
    public int LeisureBoats { get; init; }
    public int Sailboats { get; init; }
    public Spot Spot { get; init; } = null!;
    public Surfer Surfer { get; init; } = null!;
    public List<ProductUse> Products { get; init; } = [];
    public List<PollutionSighting> Sightings { get; init; } = [];
}

public sealed record ProductUse(int SessionId, string Kind);
public sealed record PollutionSighting(int SessionId, string Kind);
