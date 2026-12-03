var allowedSpots = new HashSet<int> { 2, 5, 11 };
var surfSessions = new[] { 1, 2, 11 };
foreach (var spot in surfSessions)
{
    if (allowedSpots.Contains(spot))
        Console.WriteLine(spot);
}
