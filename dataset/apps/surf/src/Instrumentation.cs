using System.Data.Common;
using System.Diagnostics;
using Microsoft.EntityFrameworkCore.Diagnostics;

namespace SurfTrack;

internal sealed class TrafficCounters
{
    private long requests;
    private long bytesIn;
    private long bytesOut;
    private long sqlQueries;
    private long httpOut;
    private long cpuStart = CpuTicks();

    internal void RecordResponse(long received, long sent)
    {
        Interlocked.Add(ref bytesIn, received);
        Interlocked.Add(ref bytesOut, sent);
        Interlocked.Increment(ref requests);
    }

    internal void RecordSql() => Interlocked.Increment(ref sqlQueries);
    internal void RecordHttpCall() => Interlocked.Increment(ref httpOut);

    internal void Reset()
    {
        Interlocked.Exchange(ref requests, 0);
        Interlocked.Exchange(ref bytesIn, 0);
        Interlocked.Exchange(ref bytesOut, 0);
        Interlocked.Exchange(ref sqlQueries, 0);
        Interlocked.Exchange(ref httpOut, 0);
        Interlocked.Exchange(ref cpuStart, CpuTicks());
    }

    internal object Snapshot()
    {
        using var process = Process.GetCurrentProcess();
        return new
        {
            requests = Interlocked.Read(ref requests),
            bytes_in = Interlocked.Read(ref bytesIn),
            bytes_out = Interlocked.Read(ref bytesOut),
            sql_queries = Interlocked.Read(ref sqlQueries),
            http_out = Interlocked.Read(ref httpOut),
            server_cpu_ms = (process.TotalProcessorTime.Ticks - Interlocked.Read(ref cpuStart))
                / (double)TimeSpan.TicksPerMillisecond,
            peak_commit_mb = OperatingSystem.IsWindows() ? process.PeakPagedMemorySize64 / 1_048_576d : (double?)null
        };
    }

    private static long CpuTicks()
    {
        using var process = Process.GetCurrentProcess();
        return process.TotalProcessorTime.Ticks;
    }
}

internal sealed class SqlCounter(TrafficCounters counters) : DbCommandInterceptor
{
    public override InterceptionResult<DbDataReader> ReaderExecuting(DbCommand command, CommandEventData eventData,
        InterceptionResult<DbDataReader> result)
    {
        counters.RecordSql();
        return result;
    }

    public override ValueTask<InterceptionResult<DbDataReader>> ReaderExecutingAsync(DbCommand command,
        CommandEventData eventData, InterceptionResult<DbDataReader> result, CancellationToken cancellationToken)
    {
        counters.RecordSql();
        return ValueTask.FromResult(result);
    }

    public override InterceptionResult<int> NonQueryExecuting(DbCommand command, CommandEventData eventData,
        InterceptionResult<int> result)
    {
        counters.RecordSql();
        return result;
    }

    public override ValueTask<InterceptionResult<int>> NonQueryExecutingAsync(DbCommand command,
        CommandEventData eventData, InterceptionResult<int> result, CancellationToken cancellationToken)
    {
        counters.RecordSql();
        return ValueTask.FromResult(result);
    }

    public override InterceptionResult<object> ScalarExecuting(DbCommand command, CommandEventData eventData,
        InterceptionResult<object> result)
    {
        counters.RecordSql();
        return result;
    }

    public override ValueTask<InterceptionResult<object>> ScalarExecutingAsync(DbCommand command,
        CommandEventData eventData, InterceptionResult<object> result, CancellationToken cancellationToken)
    {
        counters.RecordSql();
        return ValueTask.FromResult(result);
    }
}

internal sealed class TrafficMiddleware(RequestDelegate next, TrafficCounters counters)
{
    public async Task InvokeAsync(HttpContext context)
    {
        if (context.Request.Path is { Value: "/health" or "/__metrics" or "/__metrics/reset" })
        {
            await next(context);
            return;
        }

        var requestBody = context.Request.Body;
        var responseBody = context.Response.Body;
        var incoming = new MeteredStream(requestBody);
        var outgoing = new MeteredStream(responseBody);
        context.Request.Body = incoming;
        context.Response.Body = outgoing;
        try
        {
            await next(context);
        }
        finally
        {
            counters.RecordResponse(incoming.BytesRead, outgoing.BytesWritten);
            context.Response.Body = responseBody;
            context.Request.Body = requestBody;
        }
    }

    private sealed class MeteredStream(Stream inner) : Stream
    {
        internal long BytesRead { get; private set; }
        internal long BytesWritten { get; private set; }
        public override bool CanRead => inner.CanRead;
        public override bool CanSeek => inner.CanSeek;
        public override bool CanWrite => inner.CanWrite;
        public override long Length => inner.Length;
        public override long Position { get => inner.Position; set => inner.Position = value; }
        public override long Seek(long offset, SeekOrigin origin) => inner.Seek(offset, origin);
        public override void SetLength(long value) => inner.SetLength(value);
        public override void Flush() => inner.Flush();
        public override Task FlushAsync(CancellationToken cancellationToken) => inner.FlushAsync(cancellationToken);

        public override int Read(byte[] buffer, int offset, int count) => Read(buffer.AsSpan(offset, count));

        public override int Read(Span<byte> buffer)
        {
            var read = inner.Read(buffer);
            BytesRead += read;
            return read;
        }

        public override Task<int> ReadAsync(byte[] buffer, int offset, int count, CancellationToken cancellationToken) =>
            ReadAsync(buffer.AsMemory(offset, count), cancellationToken).AsTask();

        public override async ValueTask<int> ReadAsync(Memory<byte> buffer, CancellationToken cancellationToken)
        {
            var read = await inner.ReadAsync(buffer, cancellationToken);
            BytesRead += read;
            return read;
        }

        public override void Write(byte[] buffer, int offset, int count) => Write(buffer.AsSpan(offset, count));

        public override void Write(ReadOnlySpan<byte> buffer)
        {
            inner.Write(buffer);
            BytesWritten += buffer.Length;
        }

        public override Task WriteAsync(byte[] buffer, int offset, int count, CancellationToken cancellationToken) =>
            WriteAsync(buffer.AsMemory(offset, count), cancellationToken).AsTask();

        public override async ValueTask WriteAsync(ReadOnlyMemory<byte> buffer, CancellationToken cancellationToken)
        {
            await inner.WriteAsync(buffer, cancellationToken);
            BytesWritten += buffer.Length;
        }
    }
}
