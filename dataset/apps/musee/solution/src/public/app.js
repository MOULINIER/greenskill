'use strict';

const main = document.querySelector('main');
const pageUrl = new URL(location.href);
const [, section, slug] = pageUrl.pathname.split('/');
const pageSize = 12;
const entities = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };

function html(value) {
  return String(value).replace(/[&<>"']/g, character => entities[character]);
}

async function api(path, options) {
  const response = await fetch(`/api/${path}`, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error);
  return data;
}

function artImage(art) {
  return art ? `<img src="/media/${html(art)}" width="400" height="240" loading="lazy" alt="">` : '';
}

function card({ href, title, caption, summary, art, heading = 'h2' }) {
  return `<article class="tile">${artImage(art)}<div class="tile-copy">
    ${caption ? `<p class="meta">${html(caption)}</p>` : ''}
    <${heading}><a href="${href}">${title}</a></${heading}>
    <p>${html(summary)}</p></div></article>`;
}

function roomCard(room, heading) {
  return card({ href: `/salles/${room.slug}`, title: html(room.name), caption: `${room.count} pièces`, summary: room.summary, art: room.art, heading });
}

function exhibitCard(exhibit, heading) {
  const title = exhibit.titleParts
    ? exhibit.titleParts.map((part, index) => index % 2 ? `<mark>${html(part)}</mark>` : html(part)).join('')
    : html(exhibit.title);
  return card({ href: `/objets/${exhibit.id}`, title, caption: exhibit.year, summary: exhibit.summary, art: exhibit.art, heading });
}

function grid(items) {
  return `<div class="grid">${items.join('')}</div>`;
}

function page(title, intro = '', content = '', parent) {
  const breadcrumb = parent ? `<nav class="crumb" aria-label="Fil d’Ariane"><a href="/">Le Musée</a> <span aria-hidden="true">/</span> <a href="${parent.href}">${html(parent.name)}</a></nav>` : '';
  main.innerHTML = `<div class="wrap page">${breadcrumb}<h1>${html(title)}</h1>${intro ? `<p class="intro">${html(intro)}</p>` : ''}${content}</div>`;
  document.title = `${title} · Le Musée`;
}

async function home() {
  main.append(document.querySelector('#accueil').content.cloneNode(true));
  const [rooms, popular, { exhibitions }] = await Promise.all([api('rooms'), api('popular'), api('programme')]);
  const featured = exhibitions[0];
  document.querySelector('#programme').innerHTML = `<div><p class="eyebrow">Exposition temporaire</p>
    <h2>${html(featured.name)}</h2><p>${html(featured.dates)}</p></div>
    <a href="/expositions/${featured.slug}">Découvrir l’exposition</a>`;
  document.querySelector('#aperçu-salles').innerHTML = grid(rooms.slice(0, 3).map(room => roomCard(room, 'h3')));
  document.querySelector('#populaires').innerHTML = grid(popular.map(exhibit => exhibitCard(exhibit, 'h3')));
}

async function rooms() {
  if (!slug) {
    const data = await api('rooms');
    page('Les salles', 'Douze thèmes pour parcourir le musée à votre rythme.', grid(data.map(room => roomCard(room))));
    return;
  }
  const room = await api(`rooms/${slug}`);
  page(room.name, room.summary, grid(room.items.map(exhibit => exhibitCard(exhibit))), { href: '/salles', name: 'Salles' });
}

async function catalogue() {
  const current = Math.min(1_000_000, Math.max(1, Number.parseInt(pageUrl.searchParams.get('page'), 10) || 1));
  const offset = (current - 1) * pageSize;
  const { items, total, offset: first } = await api(`exhibits?offset=${offset}&limit=${pageSize}`);
  const from = offset - first;
  const cards = items.slice(from, from + pageSize).map(exhibit => exhibitCard(exhibit));
  const previous = current > 1 ? `<a href="/objets?page=${current - 1}" rel="prev">Page précédente</a>` : '';
  const next = offset + pageSize < total ? `<a href="/objets?page=${current + 1}" rel="next">Page suivante</a>` : '';
  page('Le catalogue', `${total} pièces · Page ${current}`, (cards.length ? grid(cards) : '<p>Aucune pièce sur cette page.</p>') +
    `<nav class="pager" aria-label="Pages du catalogue">${previous}${next}</nav>`);
}

async function exhibit() {
  if (!slug) return catalogue();
  const data = await api(`exhibits/${slug}`);
  const description = data.description.split('\n\n').map(paragraph => `<p>${html(paragraph)}</p>`).join('');
  const reviews = data.reviews.map(review => `<li><strong>${html(review.author)} · ${review.rating}/5</strong><p>${html(review.body)}</p></li>`).join('');
  const source = data.source ? `<p><a href="${html(data.source)}">Source du repère historique</a></p>` : '';
  const label = data.source ? 'Repère historique' : 'Scénario de démonstration';
  page(data.title, `${data.year} · ${label} · ${data.summary}`, `<div class="article">
    <div class="description">${description}${source}</div>
    <figure><img src="/media/${html(data.art)}/grand" width="900" height="540" alt=""><figcaption>${data.tags.map(html).join(' · ')}</figcaption></figure>
    </div><section class="panel"><h2>Le guide du musée</h2><p>${html(data.narrative)}</p></section>
    <section class="reviews"><h2>Avis du public</h2><ol>${reviews}</ol></section>`, { href: `/salles/${data.room}`, name: 'Salle de la pièce' });
}

async function programme(kind) {
  const exhibitions = kind === 'exhibitions';
  const title = exhibitions ? 'Expositions temporaires' : 'Les collections';
  const route = exhibitions ? 'expositions' : 'collections';
  if (slug) {
    const data = await api(`${kind}/${slug}`);
    const dates = data.dates ? `<p class="meta">${html(data.dates)}</p>` : '';
    page(data.name, data.summary, dates + grid(data.items.map(item => exhibitCard(item))), { href: `/${route}`, name: title });
    return;
  }
  const data = (await api('programme'))[kind];
  page(title, '', grid(data.map(entry => card({ href: `/${route}/${entry.slug}`, title: html(entry.name), summary: entry.summary, caption: entry.dates }))));
}

async function guidedTours() {
  const { tours } = await api('programme');
  const choices = tours.map(tour => `<article class="tile tile-copy"><h2>${html(tour.name)}</h2><p>${html(tour.summary)}</p>
    <p><button class="button" type="button" data-tour="${tour.slug}">Lancer cette visite</button></p></article>`).join('');
  page('Visites guidées', 'Choisissez un parcours de trois étapes commentées par le guide du musée.',
    `<div class="grid">${choices}</div><section id="parcours" aria-live="polite"></section>`);
  const panel = document.querySelector('#parcours');
  let latest = 0;
  for (const button of document.querySelectorAll('[data-tour]')) {
    button.addEventListener('click', async () => {
      const ticket = ++latest;
      panel.textContent = 'Le guide prépare votre parcours…';
      try {
        const tour = await api('tours', {
          method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ tour: button.dataset.tour }),
        });
        if (ticket !== latest) return;
        const stops = tour.stops.map(stop => `<li><h3><a href="/objets/${stop.id}">${html(stop.title)}</a></h3><p>${html(stop.narrative)}</p></li>`).join('');
        panel.innerHTML = `<div class="panel"><h2>${html(tour.name)}</h2><p>${html(tour.intro)}</p><ol class="tour-stops">${stops}</ol></div>`;
      } catch (error) {
        if (ticket === latest) panel.textContent = error.message;
      }
    });
  }
}

async function searchPage() {
  const initial = pageUrl.searchParams.get('q') ?? '';
  page('Rechercher une pièce', '', `<form class="search-form" action="/recherche">
    <label for="requete">Titre ou mot-clé</label><input id="requete" name="q" type="search" maxlength="80" value="${html(initial)}" placeholder="Ex. atelier, solaire, carte">
    <button class="button" type="submit">Rechercher</button></form><div class="search-results"><p role="status" id="etat-recherche"></p><div id="resultats"></div></div>`);
  const input = document.querySelector('#requete');
  const status = document.querySelector('#etat-recherche');
  const results = document.querySelector('#resultats');
  let latest = 0;
  let pending;
  let request;
  async function search() {
    const sequence = ++latest;
    const query = input.value.trim();
    if (!query) {
      results.replaceChildren();
      status.textContent = '';
      return;
    }
    try {
      request = new AbortController();
      const data = await api(`search?q=${encodeURIComponent(query)}`, { signal: request.signal });
      if (sequence !== latest) return;
      status.textContent = data.items.length ? `${data.items.length} résultat(s)` : 'Aucune pièce trouvée.';
      results.innerHTML = data.items.length ? grid(data.items.map(item => exhibitCard(item))) : '';
    } catch (error) {
      if (sequence === latest && error.name !== 'AbortError') status.textContent = error.message;
    }
  }
  input.addEventListener('input', () => {
    latest++;
    clearTimeout(pending);
    request?.abort();
    if (input.value.trim()) pending = setTimeout(search, 250);
    else search();
  });
  await search();
}

async function showVisitors() {
  try {
    const { visitors } = await api('visitors');
    document.querySelector('#frequentation').textContent = `Entrées depuis l’ouverture : ${visitors}`;
  } catch {
    document.querySelector('#frequentation').textContent = '';
  }
}

const views = {
  '': home, salles: rooms, objets: exhibit, collections: () => programme('collections'),
  expositions: () => programme('exhibitions'), visites: guidedTours, recherche: searchPage,
};
document.querySelector(`.masthead a[href="/${section}"]`)?.setAttribute('aria-current', slug ? 'true' : 'page');
views[section]().catch(error => page('Le musée', error.message));

let visitorTimer;
let visitorUpdate = 0;

function pauseVisits() {
  clearTimeout(visitorTimer);
  visitorUpdate++;
}

async function refreshVisits() {
  pauseVisits();
  if (document.hidden) return;
  const update = visitorUpdate;
  await showVisitors();
  if (update === visitorUpdate) visitorTimer = setTimeout(refreshVisits, 30_000);
}

document.addEventListener('visibilitychange', refreshVisits);
window.addEventListener('pagehide', pauseVisits);
window.addEventListener('pageshow', event => { if (event.persisted) refreshVisits(); });
refreshVisits();
