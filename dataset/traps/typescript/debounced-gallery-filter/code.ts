export function connectGalleryFilter(input: HTMLInputElement, filter: (query: string) => void) {
  let timer: ReturnType<typeof setTimeout>;
  function onInput() {
    clearTimeout(timer);
    timer = setTimeout(() => filter(input.value), 250);
  }
  input.addEventListener('input', onInput);
  return () => {
    clearTimeout(timer);
    input.removeEventListener('input', onInput);
  };
}
