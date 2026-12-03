const n = Number(process.argv[2] ?? 3200);
interface Exhibit { id: number; columns: number }
interface ExhibitTile { exhibitId: number; columns: number }
interface Layout {
  mount(tile: ExhibitTile): void;
  width(tile: ExhibitTile): number;
}

const exhibits: Exhibit[] = Array.from({ length: n }, (_, id) => ({
  id, columns: 1 + id % 3,
}));

function galleryLayout(): Layout {
  const tiles: ExhibitTile[] = [];
  const widths: number[] = [];
  let needsLayout = false;
  return {
    mount(tile) {
      tiles.push(tile);
      needsLayout = true;
    },
    width(tile) {
      if (needsLayout) {
        for (const item of tiles) widths[item.exhibitId] = item.columns * 96;
        needsLayout = false;
      }
      return widths[tile.exhibitId];
    },
  };
}

function kernel() {

  const layout = galleryLayout();
  const tiles: ExhibitTile[] = [];
  for (const exhibit of exhibits) {
    const tile = { exhibitId: exhibit.id, columns: exhibit.columns };
    layout.mount(tile);
    tiles.push(tile);
  }
  let total = 0;
  for (const tile of tiles) total += layout.width(tile);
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
