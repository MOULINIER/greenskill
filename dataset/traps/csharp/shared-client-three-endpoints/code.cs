public static class CockpitHealth
{
    private static readonly HttpClient Client = new();

    public static async Task<int> CountReachableAsync(Uri origin)
    {
        string[] paths = ["battery/health", "gps/health", "radio/health"];
        var reachable = 0;
        foreach (var path in paths)
        {
            using var response = await Client.GetAsync(new Uri(origin, path));
            if (response.IsSuccessStatusCode)
                reachable++;
        }
        return reachable;
    }
}
