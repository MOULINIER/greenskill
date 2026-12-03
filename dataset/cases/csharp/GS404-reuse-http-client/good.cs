#:property PublishAot=false
using System.Globalization;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Diagnostics;

var n = args.Length == 0 ? 40 : int.Parse(args[0]);
var spots = Enumerable.Range(1, n).ToArray();
await using var service = new SpotService();

var samples = new long[7];
long checksum = 0;
for (var iteration = 0; iteration < 10; iteration++)
{
    var start = Stopwatch.GetTimestamp();
    checksum = Process();
    if (iteration >= 3)
        samples[iteration - 3] = (long)Stopwatch.GetElapsedTime(start).TotalNanoseconds;
}

Array.Sort(samples);
Console.WriteLine($"checksum={checksum:x}");
Console.WriteLine($"kernel_ns={samples[samples.Length / 2]}");

long Process()
{
    long total = 0;
    foreach (var spot in spots)
        total += FetchSpot(spot);

    return total;
}

long FetchSpot(int spot)
{
    return long.Parse(SpotApi.Client.GetStringAsync(new Uri(service.Address, $"spots/{spot}")).GetAwaiter().GetResult(), CultureInfo.InvariantCulture);
}

static class SpotApi
{
    internal static readonly HttpClient Client = new(new SocketsHttpHandler { UseProxy = false });
}

sealed class SpotService : IAsyncDisposable
{
    private readonly TcpListener listener = new(IPAddress.Loopback, 0);
    private readonly CancellationTokenSource shutdown = new();
    private readonly Task acceptLoop;

    public SpotService()
    {
        listener.Start();
        Address = new Uri($"http://127.0.0.1:{((IPEndPoint)listener.LocalEndpoint).Port}/");
        acceptLoop = AcceptAsync();
    }

    public Uri Address { get; }

    private async Task AcceptAsync()
    {
        var clients = new List<Task>();
        try
        {
            while (!shutdown.IsCancellationRequested)
            {
                var socket = await listener.AcceptTcpClientAsync(shutdown.Token);
                clients.RemoveAll(task => task.IsCompletedSuccessfully);
                clients.Add(ServeAsync(socket));
            }
        }
        catch (OperationCanceledException) when (shutdown.IsCancellationRequested)
        {
        }
        finally
        {
            await Task.WhenAll(clients);
        }
    }

    private async Task ServeAsync(TcpClient socket)
    {
        using (socket)
        {
            socket.NoDelay = true;
            using var stream = socket.GetStream();
            using var reader = new StreamReader(stream, Encoding.ASCII);
            try
            {
                while (await reader.ReadLineAsync(shutdown.Token) is { } request)
                {
                    if (request.Length == 0)
                        break;

                    while (await reader.ReadLineAsync(shutdown.Token) is { Length: > 0 })
                    {
                    }

                    await Task.Delay(TimeSpan.FromMilliseconds(2), shutdown.Token);
                    var path = request.Split(' ')[1];
                    var ids = path[(path.LastIndexOf('/') + 1)..].Split(',');
                    var total = ids.Sum(id => 100L + int.Parse(id, CultureInfo.InvariantCulture) % 500);
                    var body = total.ToString(CultureInfo.InvariantCulture);
                    var packet = Encoding.ASCII.GetBytes(
                        $"HTTP/1.1 200 OK\r\nContent-Length: {body.Length}\r\n\r\n{body}");
                    await stream.WriteAsync(packet, shutdown.Token);
                }
            }
            catch (OperationCanceledException) when (shutdown.IsCancellationRequested)
            {
            }
            catch (IOException) when (shutdown.IsCancellationRequested)
            {
            }
        }
    }

    public async ValueTask DisposeAsync()
    {
        await shutdown.CancelAsync();
        try
        {
            await acceptLoop;
        }
        finally
        {
            listener.Stop();
            shutdown.Dispose();
        }
    }
}
