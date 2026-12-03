fn queue_labels(template: &String, entries: &[u32]) -> Vec<String> {
    let mut queue = Vec::with_capacity(entries.len());
    for id in entries {
        let mut label = template.clone();
        label.push_str(&id.to_string());
        queue.push(label);
    }
    queue
}
