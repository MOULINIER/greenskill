import { collections, exhibitions, tours } from './catalogue.js';
import { exhibitBrief, tourBrief } from './guide.js';

const exhibitFields = 'e.id, e.title, e.year, e.summary, e.collection, r.slug AS room, r.art';
const searchFields = `SELECT ${exhibitFields} FROM exhibit_search
  JOIN exhibits e ON e.id = exhibit_search.rowid JOIN rooms r ON r.id = e.room_id`;
const matchTerms = /[\p{L}\p{M}\p{N}]+/gu;

export function catalogueRoutes(db, askGuide) {
  const rooms = db.prepare(`SELECT r.id, r.slug, r.name, r.summary, r.art, count(e.id) AS count
    FROM rooms r LEFT JOIN exhibits e ON e.room_id = r.id GROUP BY r.id ORDER BY r.id`).all();
  const roomThemes = db.prepare(`SELECT DISTINCT e.room_id, t.tag FROM exhibits e
    JOIN exhibit_tags t ON t.exhibit_id = e.id ORDER BY t.tag`).all();
  const roomIndex = new Map(rooms.map(room => [room.id, { ...room, tags: [] }]));
  for (const { room_id, tag } of roomThemes) roomIndex.get(room_id).tags.push(tag);
  const roomDirectory = [...roomIndex.values()];
  const roomBySlug = db.prepare('SELECT id, slug, name, summary, art FROM rooms WHERE slug = ?');
  const exhibitById = db.prepare(`SELECT ${exhibitFields}, e.description, e.source FROM exhibits e JOIN rooms r ON r.id = e.room_id WHERE e.id = ?`);
  const roomExhibits = db.prepare(`SELECT ${exhibitFields} FROM exhibits e JOIN rooms r ON r.id = e.room_id WHERE r.id = ? ORDER BY e.id`);
  const collectionExhibits = db.prepare(`SELECT ${exhibitFields} FROM exhibits e JOIN rooms r ON r.id = e.room_id WHERE e.collection = ? ORDER BY e.id LIMIT 24`);
  const exhibitTags = db.prepare('SELECT tag FROM exhibit_tags WHERE exhibit_id = ? ORDER BY tag');
  const exhibitReviews = db.prepare('SELECT author, rating, body FROM reviews WHERE exhibit_id = ? ORDER BY id');
  const lookUp = db.prepare(`${searchFields} WHERE exhibit_search MATCH ? ORDER BY e.id LIMIT 24`);
  const popularity = db.prepare(`SELECT ${exhibitFields}, e.description, e.source
    FROM exhibits e JOIN rooms r ON r.id = e.room_id JOIN reviews v ON v.exhibit_id = e.id
    GROUP BY e.id ORDER BY sum(v.rating) DESC, e.id LIMIT 6`).all();
  const catalogueSlice = db.prepare('SELECT id, title, year, summary FROM exhibits ORDER BY id LIMIT ? OFFSET ?');
  const total = db.prepare('SELECT count(*) AS total FROM exhibits').get().total;
  const narratives = new Map();

  function tagsFor(exhibitId) {
    return exhibitTags.all(exhibitId).map(row => row.tag);
  }

  function cataloguePage(offset, limit) {
    return { items: catalogueSlice.all(limit, offset), offset, total };
  }

  function search(query) {
    const terms = query.match(matchTerms)?.slice(0, 6) ?? [];
    if (terms.length === 0) return { query, items: [] };
    const expression = terms.map(term => `"${term}"*`).join(' AND ');
    const highlights = new RegExp(`(${terms.join('|')})`, 'giu');
    const items = lookUp.all(expression).map(exhibit => ({ ...exhibit, titleParts: exhibit.title.split(highlights) }));
    return { query, items };
  }

  function guideTexts(briefs) {
    const missing = briefs.filter(brief => !narratives.has(brief.key));
    if (missing.length) {
      const batch = askGuide(missing);
      for (const [index, brief] of missing.entries()) {
        const answer = batch.then(texts => texts[index], error => {
          narratives.delete(brief.key);
          throw error;
        });
        narratives.set(brief.key, answer);
      }
    }
    return Promise.all(briefs.map(brief => narratives.get(brief.key)));
  }

  async function exhibitDetail(id) {
    const exhibit = exhibitById.get(id);
    if (!exhibit) return null;
    const [narrative] = await guideTexts([exhibitBrief(exhibit)]);
    return { ...exhibit, tags: tagsFor(id), reviews: exhibitReviews.all(id), narrative };
  }

  async function guidedTour(slug) {
    const tour = tours.find(entry => entry.slug === slug);
    if (!tour) return null;
    const entries = tour.exhibits.map(id => exhibitById.get(id));
    const [intro, ...texts] = await guideTexts([tourBrief(tour), ...entries.map(exhibitBrief)]);
    const stops = entries.map((exhibit, index) => ({ id: exhibit.id, title: exhibit.title, narrative: texts[index] }));
    return { name: tour.name, intro, stops };
  }

  return {
    roomDirectory: () => roomDirectory,
    popular: () => popularity,
    cataloguePage, search, exhibitDetail, guidedTour,
    room(slug) {
      const room = roomBySlug.get(slug);
      return room ? { ...room, items: roomExhibits.all(room.id) } : null;
    },
    programme() {
      return { collections, exhibitions, tours };
    },
    collection(slug) {
      const collection = collections.find(entry => entry.slug === slug);
      return collection ? { ...collection, items: collectionExhibits.all(slug) } : null;
    },
    exhibition(slug) {
      const exhibition = exhibitions.find(entry => entry.slug === slug);
      return exhibition ? { ...exhibition, items: exhibition.exhibits.map(id => exhibitById.get(id)) } : null;
    },
  };
}
