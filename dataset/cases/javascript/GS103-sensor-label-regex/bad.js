const n = Number(process.argv[2] ?? 550000);
const routePrefix = 'NA';
const sensorReadings = Array.from({ length: n }, (_, id) => ({
  label: (id % 4 === 0 ? 'ZA' : 'NA') + '-' + (10000 + id % 90000),
  volts: 10 + id % 5,
}));

function kernel() {
  let total = 0;
  for (const reading of sensorReadings) {
    const routePattern = new RegExp('^' + routePrefix + '-[0-9]{5}$');
    if (routePattern.test(reading.label)) total += reading.volts;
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
