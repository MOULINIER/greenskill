export function renderGallery(exhibits) {
  const widths = [];
  document.querySelector('#gallery').replaceChildren();
  for (const exhibit of exhibits) {
    const gallery = document.querySelector('#gallery');
    const card = document.createElement('article');
    card.textContent = exhibit.title;
    gallery.append(card);
    widths.push(card.getBoundingClientRect().width);
  }
  return widths;
}
