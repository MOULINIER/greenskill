const n = Number(process.argv[2] ?? 150000);
let state = 179;
const gusts = Array.from({ length: n }, () => {
  state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
  return state % 15001;
});

function kernel() {

  let peak = 0;
  for (const gust of gusts) {
    if (gust > peak) peak = gust;
  }
  return peak;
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
