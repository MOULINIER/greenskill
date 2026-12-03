const n = Number(process.argv[2] ?? 500000);
const logger = { debugEnabled: false, debug() {} };
const sensorReadings = Array.from({ length: n }, (_, id) => ({
  station: 'N-' + id % 13, millivolts: 11000 + id % 200, signal: -90 + id % 43,
}));

function kernel() {
  let total = 0;
  for (const reading of sensorReadings) {
    if (logger.debugEnabled) {
      logger.debug(`Station ${reading.station} | ${JSON.stringify(reading)}`);
    }
    total += reading.millivolts;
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
