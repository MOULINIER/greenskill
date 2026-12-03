import { createServer } from 'node:http';
import { once } from 'node:events';
import { setTimeout as delay } from 'node:timers/promises';

const n = Number(process.argv[2] ?? 28);

const server = createServer(async (request, response) => {
  await delay(2);
  const id = Number(request.url.split('/').at(-1));
  response.setHeader('content-type', 'application/json');
  response.end(JSON.stringify({ spotId: id, heightCm: 40 + id % 83 }));
});

server.listen(0, '127.0.0.1');
await once(server, 'listening');
const origin = 'http://127.0.0.1:' + server.address().port;
const spots = Array.from({ length: n }, (_, id) => id);

async function fetchSwell(spotId) {
  const response = await fetch(origin + '/swell/' + spotId);
  return response.json();
}

async function kernel() {

  let total = 0;
  const concurrency = 8;
  for (let offset = 0; offset < spots.length; offset += concurrency) {
    const batch = spots.slice(offset, offset + concurrency);
    const forecasts = await Promise.all(batch.map(fetchSwell));
    for (const forecast of forecasts) total += forecast.heightCm;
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
}
