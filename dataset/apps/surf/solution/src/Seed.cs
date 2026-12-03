using Microsoft.EntityFrameworkCore;

namespace SurfTrack;

internal static class Seed
{
    private static readonly (string City, string Spot, string Coast)[] Beaches =
    [
        ("Biarritz", "Côte des Basques", "Pays basque"),
        ("Biarritz", "Grande Plage", "Pays basque"),
        ("Anglet", "Les Cavaliers", "Pays basque"),
        ("Bidart", "Erretegia", "Pays basque"),
        ("Guéthary", "Parlementia", "Pays basque"),
        ("Saint-Jean-de-Luz", "Lafitenia", "Pays basque"),
        ("Hendaye", "Les Deux Jumeaux", "Pays basque"),
        ("Soorts-Hossegor", "La Gravière", "Landes"),
        ("Capbreton", "La Piste", "Landes"),
        ("Seignosse", "Les Estagnots", "Landes"),
        ("Vieux-Boucau", "Plage Centrale", "Landes"),
        ("Moliets-et-Maa", "L’Embouchure du Courant", "Landes"),
        ("Mimizan", "Plage du Courant", "Landes"),
        ("Biscarrosse", "Plage du Vivier", "Landes"),
        ("La Teste-de-Buch", "La Salie Nord", "Gironde"),
        ("Lège-Cap-Ferret", "Le Truc Vert", "Gironde"),
        ("Lacanau", "La Nord", "Gironde"),
        ("Carcans", "Carcans Océan", "Gironde"),
        ("Hourtin", "Plage Centrale", "Gironde"),
        ("Soulac-sur-Mer", "L’Amélie", "Gironde"),
        ("Les Mathes", "La Côte Sauvage", "Charente-Maritime"),
        ("Saint-Trojan-les-Bains", "Grande Plage", "Charente-Maritime"),
        ("Le Grand-Village-Plage", "Les Allassins", "Charente-Maritime"),
        ("Les Sables-d’Olonne", "Tanchet", "Vendée"),
        ("Bretignolles-sur-Mer", "La Sauzaie", "Vendée"),
        ("Saint-Gilles-Croix-de-Vie", "Grande Plage", "Vendée"),
        ("Saint-Jean-de-Monts", "Plage des Demoiselles", "Vendée"),
        ("Guidel", "La Falaise", "Bretagne"),
        ("Plouharnel", "Sainte-Barbe", "Bretagne"),
        ("Quiberon", "Port Blanc", "Bretagne"),
        ("Crozon", "La Palue", "Bretagne"),
        ("Plogoff", "Baie des Trépassés", "Bretagne"),
        ("Plomeur", "La Torche", "Bretagne"),
        ("Plouzané", "Le Minou", "Bretagne"),
        ("Perros-Guirec", "Trestraou", "Bretagne"),
        ("Saint-Lunaire", "Longchamp", "Bretagne"),
        ("Siouville-Hague", "Plage Centrale", "Normandie"),
        ("Étretat", "Plage des Falaises", "Normandie"),
        ("Marseille", "Plage de la Pointe Rouge", "Méditerranée"),
        ("Palavas-les-Flots", "Plage de l’Hôtel de Ville", "Méditerranée")
    ];

    internal static async Task PopulateAsync(SurfDb db)
    {
        await db.Database.EnsureCreatedAsync();
        await using var transaction = await db.Database.BeginTransactionAsync();
        if (await db.Spots.AnyAsync())
            return;

        var spots = Beaches.Select((beach, index) =>
            new Spot(index + 1, $"FR{index + 1:D3}", beach.City, beach.Spot, beach.Coast)).ToArray();
        string[] firstNames = ["Anaïs", "Malo", "Nora", "Lucas", "Chloé", "Hugo", "Inès", "Lou", "Samir", "Éloïse",
            "Maël", "Jade", "Simon", "Imane", "Noé", "Yuna", "Amine", "Léa", "Paul", "Sara"];
        string[] lastNames = ["Le Gall", "Martin", "Roux", "Dumas", "Bernard", "Diallo", "Pérez", "Thomas",
            "Rolland", "Leroy", "Garcia", "Lopez", "Petit", "Le Goff", "Moreau"];
        var surfers = firstNames.SelectMany(first => lastNames.Select(last => $"{first} {last}"))
            .Select((name, index) => new Surfer(index + 1, name)).ToArray();
        db.AddRange(spots);
        db.AddRange(surfers);
        await db.SaveChangesAsync();
        db.ChangeTracker.Clear();

        var random = new Random(20261203);
        var firstDate = new DateOnly(2026, 9, 1);
        for (var batch = 0; batch < 16; batch++)
        {
            for (var index = 0; index < 500; index++)
            {
                var start = new TimeOnly(random.Next(7, 17), random.Next(4) * 15);
                var duration = random.Next(3, 13) * 10;
                var draft = new SessionDraft(0, 0, firstDate.AddDays(random.Next(93)), start,
                    start.AddMinutes(duration), random.Next(0, 85), random.Next(0, 32),
                    random.Next(0, 4), random.Next(0, 8), random.Next(0, 5),
                    SessionDraft.ProductKinds.Where((_, index) => random.Next(10) < (index == 0 ? 8 : 3)).ToArray(),
                    SessionDraft.SightingKinds.Where(_ => random.Next(10) < 3).ToArray());
                db.Sessions.Add(draft.Build(random.Next(1, spots.Length + 1), random.Next(1, surfers.Length + 1)));
            }
            await db.SaveChangesAsync();
            db.ChangeTracker.Clear();
        }

        await transaction.CommitAsync();
    }
}
