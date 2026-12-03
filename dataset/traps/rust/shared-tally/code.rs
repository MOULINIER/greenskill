use std::sync::Mutex;

fn submit_readings(tally: &Mutex<u64>, readings: &[u64]) {
    for reading in readings {
        *tally.lock().unwrap() += *reading;
    }
}
