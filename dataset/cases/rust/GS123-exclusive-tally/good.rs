use std::sync::Mutex;
use std::time::Instant;

fn load_partition(tally: &mut Mutex<u64>, readings: &[u64]) {
    for reading in readings {
        *tally.get_mut().unwrap() += *reading;
    }
}

fn main() {
    let n = std::env::args().nth(1).map(|arg| arg.parse().unwrap()).unwrap_or(2_000_000);
    let readings: Vec<_> = (0..n).map(|i| (i % 173) as u64).collect();
    let mut durations = [0; 7];
    let mut checksum = 0;
    for trial in 0..10 {
        let mut tally = Mutex::new(0);
        let started = Instant::now();
        load_partition(&mut tally, &readings);
        let elapsed = started.elapsed().as_nanos();
        checksum = tally.into_inner().unwrap();
        if trial >= 3 {
            durations[trial - 3] = elapsed;
        }
    }
    durations.sort_unstable();
    println!("checksum={checksum:x}\nkernel_ns={}", durations[3]);
}
