fn append_offsets(export: &mut String, items: &[u64]) {
    for item in items {
        export.push_str(&format!("{item}:{}\n", export.len()));
    }
}
