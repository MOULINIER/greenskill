import { DatabaseSync } from 'node:sqlite';

interface RoomRow { id: number }
interface AttendanceRow { visitors: number }

const n = Number(process.argv[2] ?? 24000);
const db = new DatabaseSync(':memory:');
db.exec(`
  CREATE TABLE rooms (id INTEGER PRIMARY KEY);
  CREATE TABLE attendance (room_id INTEGER PRIMARY KEY, visitors INTEGER NOT NULL);
  BEGIN;
`);
const addRoom = db.prepare('INSERT INTO rooms (id) VALUES (?)');
const addAttendance = db.prepare('INSERT INTO attendance (room_id, visitors) VALUES (?, ?)');
for (let id = 0; id < n; id++) {
  addRoom.run(id);
  if (id % 4 !== 0) addAttendance.run(id, 50 + id % 71);
}
db.exec('COMMIT');

function kernel() {
  const byRoom = db.prepare('SELECT visitors FROM attendance WHERE room_id = ?');
  const rooms = db.prepare('SELECT id FROM rooms').all() as unknown as RoomRow[];
  let total = 0;
  for (const room of rooms) {
    const row = byRoom.get(room.id) as AttendanceRow | undefined;
    total += row?.visitors ?? 0;
  }
  return total;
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
}
