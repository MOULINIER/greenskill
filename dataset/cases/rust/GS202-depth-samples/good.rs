fn setup(n: usize) -> Vec<i64> {
    (0..n).map(|i| (i % 1709) as i64).collect()
}

fn run_survey<'a>(depth: &'a [i64]) -> Vec<i64> {
    let mut centimeters = Vec::with_capacity(depth.len());
    for &sample in depth {
        centimeters.push(sample * 100);
    }
    centimeters
}

fn digest(depth: Vec<i64>) -> u64 {
    depth.iter().fold(0u64, |sum, &sample| sum.wrapping_mul(131).wrapping_add(sample as u64))
}

fn main() {
    let n: usize = std::env::args().nth(1).map(|arg| arg.parse().unwrap()).unwrap_or(2000000);
    let input = setup(n);
    let mut samples = [0; 7];
    let mut checksum = 0u64;
    for run in 0..10 {
        let start = std::time::Instant::now();
        let value = run_survey(std::hint::black_box(&input));
        let elapsed = start.elapsed().as_nanos();
        checksum = checksum.wrapping_add(digest(value));
        if run >= 3 {
            samples[run - 3] = elapsed;
        }
    }
    samples.sort_unstable();
    println!("checksum={checksum:x}\nkernel_ns={}", samples[3]);
}
