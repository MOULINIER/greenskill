const n = Number(process.argv[2] ?? 36000);
const sensorReadings = Array.from({ length: n }, (_, id) => ({
  id,
  sample: { millivolts: 11000 + id % 200, timestamp: 1800000000 + id },
  station: { sector: 'Namib', tags: ['battery', 'telemetry', 'expedition'] },
}));

function kernel() {
  let total = 0;
  for (const reading of sensorReadings) {
    const calibrated = { ...reading, sample: { ...reading.sample } };
    calibrated.sample.millivolts += 15;
    total += calibrated.sample.millivolts + calibrated.sample.timestamp + calibrated.station.tags.length;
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
