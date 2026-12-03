export function mountSearch(input, showResults) {
  const search = async () => {
    const response = await fetch('/api/spots?q=' + encodeURIComponent(input.value.trim()));
    if (response.ok) showResults(await response.json());
  };
  input.addEventListener('input', search);
  return () => input.removeEventListener('input', search);
}
