use std::fmt::Write as _;
use std::time::Instant;

fn append_sessions(csv: &mut String, sessions: &[(usize, usize)]) {
    for (id, seconds) in sessions {
        write!(csv, "session,{id:08},{seconds}\n").unwrap();
    }
}

fn export_checksum(sessions: &[(usize, usize)]) -> u64 {
    let mut csv = String::with_capacity(sessions.len() * 24);
    append_sessions(&mut csv, sessions);
    csv.bytes().fold(0u64, |sum, byte| sum.wrapping_mul(31).wrapping_add(byte as u64))
}

fn main() {
    let n = std::env::args().nth(1).map(|arg| arg.parse().unwrap()).unwrap_or(400_000);
    let sessions: Vec<_> = (0..n).map(|id| (id, 900 + id % 1200)).collect();
    let mut durations = [0; 7];
    let mut checksum = 0;
    for trial in 0..10 {
        let started = Instant::now();
        checksum = export_checksum(&sessions);
        let elapsed = started.elapsed().as_nanos();
        if trial >= 3 {
            durations[trial - 3] = elapsed;
        }
    }
    durations.sort_unstable();
    println!("checksum={checksum:x}\nkernel_ns={}", durations[3]);
}
