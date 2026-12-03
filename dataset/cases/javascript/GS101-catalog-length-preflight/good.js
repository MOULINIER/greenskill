const n = Number(process.argv[2] ?? 95000);
const exhibits = Array.from({ length: n }, (_, id) => ({
  archiveId: (200600 + id).toString(36),
  year: 2006 + id % 41,
}));

function kernel() {

  const rows = [];
  for (const exhibit of exhibits) {
    rows.push(exhibit.archiveId + '\t' + exhibit.year + '\n');
  }
  return rows.join('').length;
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
