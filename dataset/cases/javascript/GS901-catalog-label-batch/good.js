import { createServer } from 'node:http';
import { once } from 'node:events';
import { setTimeout as delay } from 'node:timers/promises';

const n = Number(process.argv[2] ?? 24);

const server = createServer(async (request, response) => {
  await delay(2);
  const chunks = [];
  for await (const chunk of request) chunks.push(chunk);
  const { prompts } = JSON.parse(Buffer.concat(chunks).toString('utf8'));
  const labels = prompts.map(prompt => ({
    topic: prompt.includes('climate') ? 'climate' : 'engineering',
    summary: prompt.split(' ').slice(0, 3).join(' '),
  }));
  response.setHeader('content-type', 'application/json');
  response.end(JSON.stringify(labels));
});

server.listen(0, '127.0.0.1');
await once(server, 'listening');
const origin = 'http://127.0.0.1:' + server.address().port;
const catalogPrompts = [
  'climate models and field observations',
  'engineering archives and robotics',
  'climate sensors on research buoys',
  'engineering designs for coastal labs',
];
const exhibits = Array.from({ length: n }, (_, id) => catalogPrompts[id % catalogPrompts.length]);

async function requestLabels(prompts) {
  const response = await fetch(origin + '/labels', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ prompts }),
  });
  return response.json();
}

function score(label) {
  return label.summary.length + label.topic.length;
}

async function kernel() {

  const prompts = [...new Set(exhibits)];
  const labels = prompts.length ? await requestLabels(prompts) : [];
  const cache = new Map(prompts.map((prompt, index) => [prompt, labels[index]]));
  return exhibits.reduce((total, prompt) => total + score(cache.get(prompt)), 0);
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
