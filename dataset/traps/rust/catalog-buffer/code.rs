pub fn labels<'a>(names: &'a [&'a str]) -> String {
    let capacity = names.iter().map(|name| name.len() + 1).sum();
    let mut text = String::with_capacity(capacity);
    for name in names {
        text.push_str(name);
        text.push('\n');
    }
    text
}
