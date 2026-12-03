import { createServer } from 'node:http';
import { setTimeout } from 'node:timers/promises';
import { trackGuideCall, trackOutgoing } from './instrumentation.js';

const exhibitPrompt = 'Présente la pièce à un public de musée. Situe-la dans son époque et propose un point à observer.';
const tourPrompt = 'Accueille le public et relie le thème de la visite aux objets présentés.';

export function exhibitBrief(exhibit) {
  return { key: `piece:${exhibit.id}`, title: exhibit.title, year: exhibit.year, summary: exhibit.summary, source: exhibit.source, prompt: exhibitPrompt };
}

export function tourBrief(tour) {
  return { key: `visite:${tour.slug}`, title: tour.name, summary: tour.summary, prompt: tourPrompt };
}

function narrate(item) {
  if (item.prompt === tourPrompt) {
    return `Bienvenue dans « ${item.title} ». ${item.summary} À chaque étape, cherchez un détail qui raconte le passage de l’idée à l’usage.`;
  }
  if (item.source) return `Revenons en ${item.year} avec « ${item.title} ». ${item.summary} Quel rôle les instruments jouent-ils dans cette réussite ?`;
  return `En ${item.year}, « ${item.title} » donne à voir un travail collectif. ${item.summary} Observez les éléments qui se démontent et imaginez leur usage au cours d’un atelier.`;
}

export async function startGuide() {
  const service = createServer(async (request, response) => {
    if (request.method !== 'POST' || request.url !== '/composer') {
      response.writeHead(404).end();
      return;
    }
    try {
      const chunks = [];
      for await (const chunk of request) chunks.push(chunk);
      const { items } = JSON.parse(Buffer.concat(chunks).toString('utf8'));
      trackGuideCall();
      await setTimeout(15);
      const body = JSON.stringify({ narratives: items.map(narrate) });
      response.writeHead(200, { 'Content-Type': 'application/json' }).end(body);
    } catch {
      response.writeHead(400).end();
    }
  });
  await new Promise((resolve, reject) => {
    service.once('error', reject);
    service.listen(0, '127.0.0.1', resolve);
  });
  const url = `http://127.0.0.1:${service.address().port}/composer`;
  return async function askGuide(items) {
    trackOutgoing();
    const response = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ items }),
      signal: AbortSignal.timeout(3000),
    });
    if (!response.ok) throw new Error('Le guide est momentanément indisponible');
    const { narratives } = await response.json();
    return narratives;
  };
}
