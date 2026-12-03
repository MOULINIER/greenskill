use std::sync::Arc;

fn assign_calibrations<T>(calibration: &Arc<T>, workers: &mut [Option<Arc<T>>]) {
    for worker in workers {
        *worker = Some(Arc::clone(calibration));
    }
}
