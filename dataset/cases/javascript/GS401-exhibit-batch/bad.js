import { createServer } from 'node:http';
import { once } from 'node:events';
import { setTimeout as delay } from 'node:timers/promises';

const n = Number(process.argv[2] ?? 24);

const server = createServer(async (request, response) => {
  await delay(2);
  const url = new URL(request.url, 'http://localhost');
  const ids = url.searchParams.get('ids').split(',').map(Number);
  response.setHeader('content-type', 'application/json');
  response.end(JSON.stringify(ids.map(id => ({ id, visitors: 100 + id % 71 }))));
});

server.listen(0, '127.0.0.1');
await once(server, 'listening');
const origin = 'http://127.0.0.1:' + server.address().port;
const exhibitIds = Array.from({ length: n }, (_, id) => id);

async function visitorCounts(ids) {
  const response = await fetch(origin + '/exhibits?ids=' + ids.join(','));
  return response.json();
}

async function kernel() {

  let visitors = 0;
  for (const id of exhibitIds) {
    const [exhibit] = await visitorCounts([id]);
    visitors += exhibit.visitors;
  }
  return visitors;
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
