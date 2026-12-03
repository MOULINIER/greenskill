export function mountSearch(input, showResults) {
  let timer;
  let request;
  function search() {
    clearTimeout(timer);
    request?.abort();
    const query = input.value.trim();
    timer = setTimeout(async () => {
      const current = new AbortController();
      request = current;
      try {
        const response = await fetch('/api/spots?q=' + encodeURIComponent(query), {
          signal: current.signal,
        });
        if (response.ok) {
          const spots = await response.json();
          if (!current.signal.aborted) showResults(spots);
        }
      } catch (error) {
        if (!current.signal.aborted) showResults([], error);
      }
    }, 250);
  }
  input.addEventListener('input', search);
  return () => {
    input.removeEventListener('input', search);
    clearTimeout(timer);
    request?.abort();
  };
}
