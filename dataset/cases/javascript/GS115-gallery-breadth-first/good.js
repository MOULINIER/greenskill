const n = Number(process.argv[2] ?? 42000);
const passages = Array.from({ length: n }, (_, roomId) =>
  [roomId * 2 + 1, roomId * 2 + 2].filter(next => next < n));

function kernel() {
  const queue = [0];
  let total = 0;
  for (let head = 0; head < queue.length; head++) {
    const roomId = queue[head];
    total += roomId + 1;
    for (const next of passages[roomId]) queue.push(next);
  }
  return total;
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
