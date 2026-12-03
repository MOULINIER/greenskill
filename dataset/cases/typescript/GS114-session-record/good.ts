const n = Number(process.argv[2] ?? 600);
interface SurfSession { key: string; minutes: number }

const surfSessions: SurfSession[] = Array.from({ length: n }, (_, id) => ({
  key: 'session-' + id, minutes: 20 + id % 67,
}));

function kernel() {
  const durations = surfSessions.reduce<Record<string, number>>((table, session) => {
    table[session.key] = session.minutes;
    return table;
  }, {});
  return Object.values(durations).reduce((total, minutes) => total + minutes, 0);
}

const samples = [];
let checksum;
for (let iteration = 0; iteration < 10; iteration++) {
  const start = process.hrtime.bigint();
  checksum = kernel();
  const elapsed = process.hrtime.bigint() - start;
  if (iteration >= 3) samples.push(elapsed);
}
samples.sort((left, right) => left < right ? -1 : left > right ? 1 : 0);
console.log(`checksum=${(checksum >>> 0).toString(16)}`);
console.log(`kernel_ns=${samples[3]}`);
