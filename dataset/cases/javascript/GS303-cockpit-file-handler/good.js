import { createServer } from 'node:http';
import { once } from 'node:events';
import { setTimeout as delay } from 'node:timers/promises';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
const n = Number(process.argv[2] ?? 40);

const directory = mkdtempSync(join(tmpdir(), 'namib-archive-'));
const snapshot = join(directory, 'telemetry.ndjson');
const record = JSON.stringify({ station: 'NAM-11', gustKmh: 59, batteryMv: 11825 });
writeFileSync(snapshot, (record + '\n').repeat(16_384));

const archive = readFileSync(snapshot);
const server = createServer(async (request, response) => {
  await delay(2);
  if (request.url !== '/archive') {
    response.writeHead(404).end();
    return;
  }
  response.setHeader('content-type', 'application/octet-stream');
  response.end(archive);
});

server.listen(0, '127.0.0.1');
await once(server, 'listening');
const origin = 'http://127.0.0.1:' + server.address().port;

async function archiveLength() {
  const response = await fetch(origin + '/archive');
  const archive = new Uint8Array(await response.arrayBuffer());
  return archive.length + archive[0] + archive.at(-1);
}

async function kernel() {

  let total = 0;
  for (let offset = 0; offset < n; offset += 8) {
    const batch = Array.from({ length: Math.min(8, n - offset) }, archiveLength);
    const sizes = await Promise.all(batch);
    for (const size of sizes) total += size;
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
  await new Promise(resolve => {
    server.close(resolve);
    server.closeAllConnections();
  });
  rmSync(directory, { recursive: true, force: true });
}
