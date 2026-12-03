const n = Number(process.argv[2] ?? 160000);
const exhibits = Array.from({ length: n }, (_, id) => 'Exhibit ' + id.toString(36) + '\n');

function kernel() {
  let catalog = '';
  for (const exhibit of exhibits) {
    catalog += exhibit;
  }
  let total = 0;
  for (let offset = 0; offset < catalog.length; offset += 17) {
    total += catalog.charCodeAt(offset);
  }
  return total + catalog.length;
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
