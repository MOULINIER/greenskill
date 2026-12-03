use std::time::Instant;

#[inline(never)]
fn label_signature(template: &str, id: usize) -> u64 {
    let bytes = template.as_bytes();
    let first = bytes[id % bytes.len()] as u64;
    let last = bytes[id.wrapping_mul(127) % bytes.len()] as u64;
    first * 257 + last
}

fn preview_checksum(template: &String, entries: usize) -> u64 {
    let mut checksum = 0u64;
    for id in 0..entries {
        let signature = label_signature(template.clone().as_str(), id);
        checksum = checksum.wrapping_mul(31).wrapping_add(signature);
    }
    checksum
}

fn main() {
    let n = std::env::args().nth(1).map(|arg| arg.parse().unwrap()).unwrap_or(1_000_000);
    let template = "Museum archive / cultural heritage / accession record / ".repeat(128);
    let mut durations = [0; 7];
    let mut checksum = 0;
    for trial in 0..10 {
        let started = Instant::now();
        checksum = preview_checksum(&template, n);
        let elapsed = started.elapsed().as_nanos();
        if trial >= 3 {
            durations[trial - 3] = elapsed;
        }
    }
    durations.sort_unstable();
    println!("checksum={checksum:x}\nkernel_ns={}", durations[3]);
}
