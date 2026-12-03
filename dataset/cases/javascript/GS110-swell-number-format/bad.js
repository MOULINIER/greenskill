const n = Number(process.argv[2] ?? 4500);
const waveHeights = Array.from({ length: n }, (_, id) => (100 + id % 390) / 100);
const locale = 'fr-FR';
const options = { style: 'unit', unit: 'meter', minimumFractionDigits: 2 };

function kernel() {
  let total = 0;
  for (const height of waveHeights) {
    const formatter = new Intl.NumberFormat(locale, options);
    const label = formatter.format(height);
    total += label.length + label.charCodeAt(0) + label.charCodeAt(3);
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
