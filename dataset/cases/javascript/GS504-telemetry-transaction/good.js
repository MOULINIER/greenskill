import { DatabaseSync } from 'node:sqlite';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const n = Number(process.argv[2] ?? 128);
const directory = mkdtempSync(join(tmpdir(), 'namib-journal-'));
const journal = join(directory, 'readings.sqlite');
const db = new DatabaseSync(journal);
db.exec('PRAGMA journal_mode = WAL; PRAGMA synchronous = FULL;');
db.exec('CREATE TABLE readings (id INTEGER PRIMARY KEY, millivolts INTEGER NOT NULL)');
const readings = Array.from({ length: n }, (_, id) => ({
  id, millivolts: 11000 + id % 200,
}));
const insert = db.prepare('INSERT INTO readings (id, millivolts) VALUES (?, ?)');
const summarize = db.prepare('SELECT COALESCE(SUM(millivolts), 0) AS total FROM readings');

function kernel() {
  db.exec('DELETE FROM readings');
  db.exec('BEGIN');
  try {
    for (const reading of readings) {
      insert.run(reading.id, reading.millivolts);
    }
    db.exec('COMMIT');
  } catch (error) {
    db.exec('ROLLBACK');
    throw error;
  }
  return summarize.get().total;
}

try {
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

} finally {
  db.close();
  rmSync(directory, { recursive: true, force: true });
}
