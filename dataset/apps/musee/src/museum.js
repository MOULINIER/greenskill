import { collections, exhibitions, tours } from './catalogue.js';
import { exhibitBrief, tourBrief } from './guide.js';

const exhibitFields = 'e.id, e.title, e.year, e.summary, e.collection, r.slug AS room, r.art';
const searchFields = `SELECT ${exhibitFields} FROM exhibit_search
  JOIN exhibits e ON e.id = exhibit_search.rowid JOIN rooms r ON r.id = e.room_id`;
const matchTerms = /[\p{L}\p{M}\p{N}]+/gu;

export function catalogueRoutes(db, askGuide) {
  const allRooms = db.prepare('SELECT id, slug, name, summary, art FROM rooms ORDER BY id');
  const roomBySlug = db.prepare('SELECT id, slug, name, summary, art FROM rooms WHERE slug = ?');
  const exhibitById = db.prepare(`SELECT ${exhibitFields}, e.description, e.source FROM exhibits e JOIN rooms r ON r.id = e.room_id WHERE e.id = ?`);
  const roomExhibits = db.prepare(`SELECT ${exhibitFields} FROM exhibits e JOIN rooms r ON r.id = e.room_id WHERE r.id = ? ORDER BY e.id`);
  const collectionExhibits = db.prepare(`SELECT ${exhibitFields} FROM exhibits e JOIN rooms r ON r.id = e.room_id WHERE e.collection = ? ORDER BY e.id LIMIT 24`);
  const exhibitTags = db.prepare('SELECT tag FROM exhibit_tags WHERE exhibit_id = ? ORDER BY tag');
  const exhibitReviews = db.prepare('SELECT author, rating, body FROM reviews WHERE exhibit_id = ? ORDER BY id');
  const lookUp = db.prepare(`${searchFields} WHERE exhibit_search MATCH ? ORDER BY e.id LIMIT 24`);
  const rankingInput = db.prepare('SELECT exhibit_id, rating FROM reviews');

  function tagsFor(exhibitId) {
    return exhibitTags.all(exhibitId).map(row => row.tag);
  }

  function roomDirectory() {
    const rooms = allRooms.all();
    for (const room of rooms) {
      const entries = db.prepare('SELECT id FROM exhibits WHERE room_id = ?').all(room.id);
      const themes = new Set();
      for (const entry of entries) {
        const labels = db.prepare('SELECT tag FROM exhibit_tags WHERE exhibit_id = ?').all(entry.id);
        for (const { tag } of labels) themes.add(tag);
      }
      room.count = entries.length;
      room.tags = [...themes].sort();
    }
    return rooms;
  }

  function cataloguePage() {
    const items = db.prepare('SELECT * FROM exhibits ORDER BY id').all();
    return { items, offset: 0, total: items.length };
  }

  function search(query) {
    const terms = query.match(matchTerms)?.slice(0, 6) ?? [];
    if (terms.length === 0) return { query, items: [] };
    const expression = terms.map(term => `"${term}"*`).join(' AND ');
    const rows = lookUp.all(expression);
    const items = [];
    for (const row of rows) {
      const exhibit = JSON.parse(JSON.stringify(row));
      const highlights = new RegExp(`(${terms.join('|')})`, 'giu');
      exhibit.titleParts = exhibit.title.split(highlights);
      items.push(exhibit);
    }
    return { query, items };
  }

  function popular() {
    const scores = new Map();
    const ballot = rankingInput.all();
    for (const { exhibit_id, rating } of ballot) {
      scores.set(exhibit_id, (scores.get(exhibit_id) ?? 0) + rating);
    }
    const positions = [...scores.entries()].sort((a, b) => b[1] - a[1] || a[0] - b[0]);
    return positions.slice(0, 6).map(([id]) => exhibitById.get(id));
  }

  async function exhibitDetail(id) {
    const exhibit = exhibitById.get(id);
    if (!exhibit) return null;
    const [narrative] = await askGuide([exhibitBrief(exhibit)]);
    return { ...exhibit, tags: tagsFor(id), reviews: exhibitReviews.all(id), narrative };
  }

  async function guidedTour(slug) {
    const tour = tours.find(entry => entry.slug === slug);
    if (!tour) return null;
    const entries = tour.exhibits.map(id => exhibitById.get(id));
    const [intro] = await askGuide([tourBrief(tour)]);
    const stops = [];
    for (const exhibit of entries) {
      const [narrative] = await askGuide([exhibitBrief(exhibit)]);
      stops.push({ id: exhibit.id, title: exhibit.title, narrative });
    }
    return { name: tour.name, intro, stops };
  }

  return {
    roomDirectory, cataloguePage, search, popular, exhibitDetail, guidedTour,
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
