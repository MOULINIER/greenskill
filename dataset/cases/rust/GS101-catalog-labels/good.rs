fn setup(n: usize) -> Vec<String> {
    (0..n).map(|i| format!("notice_{i}")).collect()
}

fn run_survey(labels: &[String]) -> String {
    let capacity = labels.iter().map(|label| label.len() + 1).sum();
    let mut listing = String::with_capacity(capacity);
    for label in labels {
        listing.push_str(label);
        listing.push('\n');
    }
    listing
}

fn digest(listing: String) -> u64 {
    listing.bytes().fold(0u64, |sum, b| sum.wrapping_mul(131).wrapping_add(u64::from(b)))
}

fn main() {
    let n: usize = std::env::args().nth(1).map(|arg| arg.parse().unwrap()).unwrap_or(11000);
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
