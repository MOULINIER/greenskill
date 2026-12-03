use std::sync::Arc;
use std::time::Instant;

struct Calibration {
    gains: [u32; 4],
}

fn reading_checksum(config: &Arc<Calibration>, samples: &[u32]) -> u64 {
    let mut checksum = 0u64;
    for sample in samples {
        let gain = Arc::clone(&config).as_ref().gains[(sample & 3) as usize];
        checksum = checksum.wrapping_add(u64::from(sample.wrapping_mul(gain)));
    }
    checksum
}

fn main() {
    let n = std::env::args().nth(1).map(|arg| arg.parse().unwrap()).unwrap_or(2_000_000);
    let config = Arc::new(Calibration { gains: [13, 61, 93, 177] });
    let samples: Vec<_> = (0..n).map(|i| (i as u32).wrapping_mul(0x9e3779b9)).collect();
    let mut durations = [0; 7];
    let mut checksum = 0;
    for trial in 0..10 {
        let started = Instant::now();
        checksum = reading_checksum(&config, &samples);
        let elapsed = started.elapsed().as_nanos();
        if trial >= 3 {
            durations[trial - 3] = elapsed;
        }
    }
    durations.sort_unstable();
    println!("checksum={checksum:x}\nkernel_ns={}", durations[3]);
}
