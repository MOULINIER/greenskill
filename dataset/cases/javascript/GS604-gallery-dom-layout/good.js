export function renderGallery(exhibits) {
  const gallery = document.querySelector('#gallery');
  const fragment = document.createDocumentFragment();
  const cards = [];
  for (const exhibit of exhibits) {
    const card = document.createElement('article');
    card.textContent = exhibit.title;
    fragment.append(card);
    cards.push(card);
  }
  gallery.replaceChildren(fragment);
  return cards.map(card => card.getBoundingClientRect().width);
}
