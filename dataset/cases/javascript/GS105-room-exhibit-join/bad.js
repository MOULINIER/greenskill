const n = Number(process.argv[2] ?? 5500);
const rooms = Array.from({ length: n }, (_, id) => ({ id, floor: 1 + id % 9 }));
const exhibits = Array.from({ length: n }, (_, id) => ({
  roomId: (id * 17) % n,
  visitors: 100 + id % 87,
}));

function kernel() {

  let total = 0;
  for (const exhibit of exhibits) {
    for (const room of rooms) {
      if (room.id === exhibit.roomId) {
        total += room.floor * exhibit.visitors;
        break;
      }
    }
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
