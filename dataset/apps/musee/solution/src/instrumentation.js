const totals = { requests: 0, bytes_in: 0, bytes_out: 0, sql_queries: 0, http_out: 0, guide_calls: 0 };
let cpuStart = process.cpuUsage();

export function resetMetrics() {
  for (const key of Object.keys(totals)) totals[key] = 0;
  cpuStart = process.cpuUsage();
}

export function readMetrics() {
  const cpu = process.cpuUsage(cpuStart);
  return { ...totals, server_cpu_ms: (cpu.user + cpu.system) / 1000 };
}

export function trackDatabase(connection) {
  return {
    exec(sql) {
      totals.sql_queries++;
      return connection.exec(sql);
    },
    prepare(sql) {
      const statement = connection.prepare(sql);
      return {
        all(...values) {
          totals.sql_queries++;
          return statement.all(...values);
        },
        get(...values) {
          totals.sql_queries++;
          return statement.get(...values);
        },
        run(...values) {
          totals.sql_queries++;
          return statement.run(...values);
        },
      };
    },
  };
}

export function trackExchange(request) {
  totals.requests++;
  request.on('data', chunk => { totals.bytes_in += chunk.length; });
}

export function trackResponse(bytes) {
  totals.bytes_out += bytes;
}

export function trackOutgoing() {
  totals.http_out++;
}

export function trackGuideCall() {
  totals.guide_calls++;
}
