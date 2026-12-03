namespace SurfTrack;

public sealed record SessionDraft(int SpotId, int SurferId, DateOnly? Date, TimeOnly? Start, TimeOnly? End,
    int Bathers, int Practitioners, int FishingBoats, int LeisureBoats, int Sailboats,
    string[]? Products, string[]? Sightings)
{
    internal static readonly string[] ProductKinds =
        ["sunscreen", "perfume", "moisturiser", "makeup", "fuel", "cigarette", "fertiliser", "paint"];
    internal static readonly string[] SightingKinds =
        ["plastic", "foam", "oil", "algae", "turbidity", "debris"];

    internal bool IsValid() =>
        Date is not null && Start is not null && End > Start &&
        Bathers >= 0 && Practitioners >= 0 && FishingBoats >= 0 && LeisureBoats >= 0 && Sailboats >= 0 &&
        (Products ?? []).All(ProductKinds.Contains) && (Sightings ?? []).All(SightingKinds.Contains);

    internal Session Build(int spotId, int surferId) => new()
    {
        SpotId = spotId,
        SurferId = surferId,
        Date = Date!.Value,
        Start = Start!.Value,
        End = End!.Value,
        DurationMinutes = (int)(End.Value - Start.Value).TotalMinutes,
        Bathers = Bathers,
        Practitioners = Practitioners,
        FishingBoats = FishingBoats,
        LeisureBoats = LeisureBoats,
        Sailboats = Sailboats,
        Products = (Products ?? []).Distinct(StringComparer.Ordinal).Select(kind => new ProductUse(0, kind)).ToList(),
        Sightings = (Sightings ?? []).Distinct(StringComparer.Ordinal).Select(kind => new PollutionSighting(0, kind)).ToList()
    };
}
