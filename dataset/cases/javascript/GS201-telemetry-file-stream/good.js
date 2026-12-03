import { closeSync, openSync, createReadStream, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createInterface } from 'node:readline';

const n = Number(process.argv[2] ?? 600000);
const directory = mkdtempSync(join(tmpdir(), 'namib-telemetry-'));
const readings = join(directory, 'sensor-readings.csv');
const stations = Array.from({ length: 256 }, (_, id) => 'NAM-' + id + ',' + (11000 + id % 120) + ',412\n');
const block = stations.join('').repeat(64);
const blockSize = stations.length * 64;
const archive = openSync(readings, 'w');
try {
  let remaining = n;
  while (remaining >= blockSize) {
    writeFileSync(archive, block);
    remaining -= blockSize;
  }
  writeFileSync(archive, stations.join('').repeat(Math.floor(remaining / stations.length)));
  writeFileSync(archive, stations.slice(0, remaining % stations.length).join(''));
} finally {
  closeSync(archive);
}

function millivolts(line) {
  const start = line.indexOf(',') + 1;
  return Number(line.slice(start, line.indexOf(',', start)));
}

async function kernel() {

  const lines = createInterface({ input: createReadStream(readings), crlfDelay: Infinity });
  let total = 0;
  for await (const line of lines) {
    if (line) total += millivolts(line);
  }
  return total;
}

try {
  const samples = [];
  let checksum;
  for (let iteration = 0; iteration < 10; iteration++) {
    const start = process.hrtime.bigint();
    checksum = await kernel();
    const elapsed = process.hrtime.bigint() - start;
    if (iteration >= 3) samples.push(elapsed);
  }
  samples.sort((left, right) => left < right ? -1 : left > right ? 1 : 0);
  console.log(`checksum=${(checksum >>> 0).toString(16)}`);
  console.log(`kernel_ns=${samples[3]}`);

} finally {
  rmSync(directory, { recursive: true, force: true });
}
