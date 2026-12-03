import { DatabaseSync } from 'node:sqlite';
import { trackDatabase } from './instrumentation.js';

const galleries = [
  ['vivant', 'Le vivant', 'Cellules, espèces et milieux en dialogue.', 'feuille', 'la restauration écologique', 'les zones humides'],
  ['energie', 'Énergies', 'Produire, partager et ménager l’énergie.', 'soleil', 'le stockage solaire', 'les réseaux de quartier'],
  ['sante', 'Prendre soin', 'Des outils pour mieux comprendre et accompagner.', 'onde', 'le diagnostic mobile', 'les dispensaires itinérants'],
  ['ciel', 'Mondes lointains', 'Regarder plus loin, de la Terre aux étoiles.', 'orbite', 'l’observation astronomique', 'les observatoires ouverts'],
  ['oceans', 'Océans', 'Ce que la mer révèle et ce que nous lui devons.', 'onde', 'la cartographie marine', 'les littoraux'],
  ['habitat', 'Habiter', 'Des lieux qui s’adaptent à leurs habitants.', 'soleil', 'la construction réversible', 'les logements collectifs'],
  ['mobilite', 'Se déplacer', 'Relier les territoires à hauteur humaine.', 'orbite', 'le transport partagé', 'les petites villes'],
  ['cultures', 'Cultures ouvertes', 'Conserver et transmettre des savoirs en mouvement.', 'feuille', 'les archives participatives', 'les bibliothèques publiques'],
  ['nourrir', 'Nourrir', 'Des sols à la table, d’autres façons de produire.', 'feuille', 'la culture en commun', 'les fermes urbaines'],
  ['numerique', 'Communs numériques', 'Coder et apprendre avec des ressources partagées.', 'orbite', 'les réseaux libres', 'les ateliers publics'],
  ['matiere', 'Matières', 'Réparer, transformer et réemployer.', 'soleil', 'le réemploi des matériaux', 'les ateliers de réparation'],
  ['solidarites', 'Faire ensemble', 'Organiser les solidarités du quotidien.', 'onde', 'l’entraide locale', 'les maisons de quartier'],
];

export const collections = [
  { slug: 'quotidien', name: 'Changer le quotidien', summary: 'Des gestes familiers transformés par de nouvelles idées.' },
  { slug: 'communs', name: 'Construire en commun', summary: 'Des inventions qui circulent entre ateliers, laboratoires et quartiers.' },
  { slug: 'milieux', name: 'Prendre soin des milieux', summary: 'Des expériences pour mieux vivre avec ce qui nous entoure.' },
];

export const exhibitions = [
  { slug: 'reparer', name: 'Le droit à la réparation', dates: 'Du 3 décembre 2026 au 21 mars 2027', summary: 'Démonter, comprendre et prolonger la vie des objets.', exhibits: [501, 251, 451] },
  { slug: 'frontieres', name: 'Au-delà de l’horizon', dates: 'Du 15 janvier au 18 avril 2027', summary: 'Une traversée entre les profondeurs marines et les confins du ciel.', exhibits: [151, 201, 202] },
];

export const tours = [
  { slug: 'vivre-ensemble', name: 'Vivre ensemble', summary: 'De l’atelier au quartier, comment les techniques changent nos liens.', exhibits: [251, 301, 551] },
  { slug: 'eau-ciel', name: 'De l’eau au ciel', summary: 'Observer les mondes du plus proche au plus lointain.', exhibits: [1, 201, 151] },
  { slug: 'reemploi', name: 'La deuxième vie des objets', summary: 'Une visite sur les matériaux, leur transport et leur retour à l’atelier.', exhibits: [501, 301, 251] },
  { slug: 'savoirs', name: 'Partager les savoirs', summary: 'Des outils pour documenter, soigner et apprendre ensemble.', exhibits: [351, 101, 451] },
];

export const tags = ['prototype', 'terrain', 'coopération', 'réparation', 'mesure', 'transmission', 'accessibilité', 'sobriété', 'recherche', 'service public'];
const forms = ['Carnet ouvert', 'Station mobile', 'Atelier coopératif', 'Kit d’initiation', 'Observatoire citoyen', 'Laboratoire itinérant', 'Carte collaborative', 'Mesure embarquée', 'Maquette publique', 'Réseau d’essai'];
const sites = ['du littoral', 'de vallée', 'de montagne', 'des plaines', 'du quartier'];
const approaches = ['adapter les outils aux usages observés', 'comparer les récits de terrain', 'réduire le temps de préparation', 'rendre les mesures comparables', 'partager les plans avec les équipes voisines'];
const traces = ['dessins annotés', 'photographies de montage', 'carnets de terrain', 'schémas de câblage', 'fiches d’entretien'];
const reviews = ['La salle donne envie de poursuivre la visite.', 'Les liens avec les usages quotidiens sont très clairs.', 'Le témoignage de terrain m’a particulièrement intéressé.', 'La présentation aide à comprendre les étapes du projet.', 'J’ai aimé découvrir une application que je ne connaissais pas.'];
const landmarks = new Map([
  [51, {
    year: 2016, title: 'Le tour du monde de Solar Impulse 2',
    summary: 'Un avion solaire et électrique achève un tour du monde par étapes.',
    description: 'Bertrand Piccard et André Borschberg se relaient aux commandes de Solar Impulse 2 lors du voyage de 2015 à 2016. L’avion expérimental emporte des cellules solaires et des batteries.\n\nLa traversée invite à regarder ensemble la production d’énergie, sa mise en réserve et les choix d’itinéraire. L’appareil est conçu pour la démonstration de ces techniques.',
    source: 'https://aroundtheworld.solarimpulse.com/adventure/human-challenge-1',
  }],
  [151, {
    year: 2022, title: 'Le premier champ profond de Webb',
    summary: 'Un amas de galaxies sert de loupe naturelle pour regarder l’Univers lointain.',
    description: 'En juillet 2022, la NASA présente une image infrarouge de l’amas de galaxies SMACS 0723, prise par le télescope James Webb.\n\nLa masse de cet amas courbe la lumière qui arrive de derrière lui. Cet effet, appelé lentille gravitationnelle, permet de distinguer des galaxies beaucoup plus éloignées.',
    source: 'https://www.nasa.gov/news-release/president-biden-reveals-first-image-from-nasas-webb-telescope/',
  }],
  [201, {
    year: 2022, title: 'SWOT, cartographier les eaux de la Terre',
    summary: 'Un satellite mesure la hauteur des eaux de surface sur les continents et dans l’océan.',
    description: 'Le satellite SWOT est lancé en décembre 2022. Son radar aide à mesurer la hauteur de l’eau sur des cours d’eau, des lacs et en mer.\n\nCette mission associe l’observation des océans au suivi des eaux continentales. Elle fournit aux équipes des mesures pour étudier aussi bien les courants que les variations des réserves d’eau.',
    source: 'https://www.jpl.nasa.gov/news/nasa-launches-international-mission-to-survey-earths-water/',
  }],
]);

export function createCatalogue() {
  const db = trackDatabase(new DatabaseSync(':memory:'));
  db.exec(`
    PRAGMA foreign_keys = ON;
    CREATE TABLE rooms (id INTEGER PRIMARY KEY, slug TEXT UNIQUE, name TEXT, summary TEXT, art TEXT);
    CREATE TABLE exhibits (
      id INTEGER PRIMARY KEY, room_id INTEGER REFERENCES rooms(id), year INTEGER, title TEXT,
      summary TEXT, collection TEXT, description TEXT, curator_notes TEXT, workshop_log TEXT, source TEXT
    );
    CREATE TABLE exhibit_tags (exhibit_id INTEGER REFERENCES exhibits(id), tag TEXT, PRIMARY KEY (exhibit_id, tag));
    CREATE TABLE reviews (id INTEGER PRIMARY KEY, exhibit_id INTEGER REFERENCES exhibits(id), author TEXT, rating INTEGER, body TEXT);
    CREATE INDEX exhibits_room ON exhibits(room_id, id);
    CREATE INDEX exhibits_collection ON exhibits(collection, id);
    CREATE INDEX reviews_exhibit ON reviews(exhibit_id, id);
    CREATE VIRTUAL TABLE exhibit_search USING fts5(title, summary, content='exhibits', content_rowid='id');
  `);
  const insertRoom = db.prepare('INSERT INTO rooms VALUES (?, ?, ?, ?, ?)');
  const insertExhibit = db.prepare('INSERT INTO exhibits VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)');
  const insertTag = db.prepare('INSERT INTO exhibit_tags VALUES (?, ?)');
  const insertReview = db.prepare('INSERT INTO reviews (exhibit_id, author, rating, body) VALUES (?, ?, ?, ?)');
  db.exec('BEGIN');
  for (const [index, [slug, name, summary, art, theme, field]] of galleries.entries()) {
    const roomId = index + 1;
    insertRoom.run(roomId, slug, name, summary, art);
    for (let entry = 0; entry < 50; entry++) {
      const id = index * 50 + entry + 1;
      const form = forms[entry % forms.length];
      const site = sites[Math.floor(entry / forms.length)];
      const year = 2006 + (entry * 7 + index * 3) % 41;
      const approach = approaches[(entry + index) % approaches.length];
      const trace = traces[(entry * 3 + index) % traces.length];
      const title = `${form} ${site} · ${theme}`;
      const teaser = `Une expérience sur ${theme} dans ${field}, pensée pour ${approach}.`;
      const description = [
        `Dans la salle « ${name} », cette pièce raconte une étape de ${theme}. Le récit part d’une question formulée dans ${field} : comment ${approach} lorsque plusieurs équipes interviennent sur un même territoire ? C’est à cette question que répond ${form.toLowerCase()} ${site}.`,
        `Les premières séances ont réuni des bénévoles, des habitants et des personnes chargées de l’entretien. Leurs échanges ont servi à dessiner plusieurs versions. À chaque essai, le groupe a relevé les difficultés rencontrées, le matériel disponible et les gestes que chacun pouvait reprendre à son compte. Les ${trace} ont gardé la mémoire de ces échanges.`,
        `L’objet exposé représente la version documentée pour ${year}. Ses éléments démontables ont permis des démonstrations dans des lieux différents. Les équipes pouvaient garder des pièces de côté pour les remplacer sur place et expliquer le fonctionnement à partir d’un exemple réel. Ce principe donnait aux participants la possibilité de proposer eux-mêmes des variantes.`,
        `Dans ${field}, le passage de la démonstration à un usage régulier a demandé de trouver un lieu d’accueil et de choisir qui préparerait les séances. Les décisions ont été consignées avec les essais. L’équipe a retenu un calendrier commun et des descriptions assez précises pour être relues par un groupe qui découvrait le projet.`,
        `La vitrine rassemble les principaux éléments de ce parcours, du dessin initial au premier atelier ouvert. En la parcourant, on peut comparer les problèmes signalés par les premiers utilisateurs et ceux relevés lors des séances suivantes. Le dossier présente aussi les questions encore débattues au moment de la transmission.`,
      ].join('\n\n');
      const curatorNotes = `Le dossier de ${year} réunit des ${trace} et des éléments de correspondance. Les auteurs décrivent les choix retenus, les matériaux employés et le rôle de chaque atelier. Les témoignages sur ${theme} ont été rassemblés par séance et vérifiés à partir du registre des prêts.`;
      const workshopLog = `Les séances dans ${field} alternent préparation, montage et rencontre avec le public. Le registre conserve les variantes ${site}, les observations, les pièces confiées à d’autres équipes et les conditions du retour en salle. Les fiches accompagnent le matériel et permettent de refaire chaque étape.`;
      const landmark = landmarks.get(id);
      insertExhibit.run(id, roomId, landmark?.year ?? year, landmark?.title ?? title, landmark?.summary ?? teaser,
        collections[(entry + index) % collections.length].slug, landmark?.description ?? description,
        landmark ? '' : curatorNotes, landmark ? '' : workshopLog, landmark?.source ?? null);
      const tagIndex = (entry + index * 3) % tags.length;
      insertTag.run(id, tags[tagIndex]);
      insertTag.run(id, tags[(tagIndex + 3) % tags.length]);
      for (let slot = 0; slot < reviews.length; slot++) {
        const rating = 2 + (id * (slot + 3) + slot + Math.floor(id / 11)) % 4;
        insertReview.run(id, `Visiteur ${((id * 17 + slot * 37) % 397) + 1}`, rating, reviews[(entry + slot) % reviews.length]);
      }
    }
  }
  db.exec("INSERT INTO exhibit_search (exhibit_search) VALUES ('rebuild')");
  db.exec('COMMIT');
  return db;
}
