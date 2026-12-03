const n = Number(process.argv[2] ?? 8500);
const surfSessions = Array.from({ length: n }, (_, id) => ({ id, minutes: 15 + id % 82 }));

function kernel() {

  const durations = surfSessions.reduce((list, session) => {
    list.push(session.minutes);
    return list;
  }, []);
  return durations.reduce((total, minutes) => total + minutes, 0);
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
