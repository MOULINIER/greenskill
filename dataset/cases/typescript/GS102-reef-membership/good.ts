const n = Number(process.argv[2] ?? 6500);
interface SurfSession { spotId: number; minutes: number }
const spots = Array.from({ length: n }, (_, id) => id * 2);
const surfSessions: SurfSession[] = Array.from({ length: n }, (_, id) => ({ spotId: id * 3, minutes: 20 + id % 40 }));

function kernel() {
  const monitored = new Set(spots);
  let minutes = 0;
  for (const session of surfSessions) {
    if (monitored.has(session.spotId)) minutes += session.minutes;
  }
  return minutes;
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
