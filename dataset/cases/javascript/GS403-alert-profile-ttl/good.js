import { createServer } from 'node:http';
import { once } from 'node:events';
import { setTimeout as delay } from 'node:timers/promises';

const n = Number(process.argv[2] ?? 24);

const server = createServer(async (request, response) => {
  await delay(2);
  response.setHeader('content-type', 'application/json');
  response.end(JSON.stringify({ windThreshold: 50, visibilityThreshold: 120 }));
});

server.listen(0, '127.0.0.1');
await once(server, 'listening');
const origin = 'http://127.0.0.1:' + server.address().port;

const gusts = Array.from({ length: n }, (_, id) => 40 + id % 61);

async function fetchProfile() {
  const response = await fetch(origin + '/alerts/profile');
  return response.json();
}

async function kernel() {

  let alerts = 0;
  const ttlMs = 30_000;
  let profile;
  let expiresAt = 0;
  for (const gust of gusts) {
    if (performance.now() >= expiresAt) {
      profile = await fetchProfile();
      expiresAt = performance.now() + ttlMs;
    }
    if (gust >= profile.windThreshold) alerts++;
  }
  return alerts;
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
}
