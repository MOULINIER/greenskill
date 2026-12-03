import { createServer } from 'node:http';
import { readFileSync } from 'node:fs';
import { readFile } from 'node:fs/promises';
import { parseArgs } from 'node:util';
import { createCatalogue } from './catalogue.js';
import { startGuide } from './guide.js';
import { catalogueRoutes } from './museum.js';
import { readMetrics, resetMetrics, trackExchange, trackResponse } from './instrumentation.js';

const publicRoot = new URL('./public/', import.meta.url);
const assets = new Map([
  ['/site.css', ['site.css', 'text/css; charset=utf-8']],
  ['/app.js', ['app.js', 'text/javascript; charset=utf-8']],
  ['/assets/dm-sans.woff2', ['assets/dm-sans.woff2', 'font/woff2']],
  ['/media/hero', ['assets/hero.png', 'image/png']],
]);
for (const art of ['feuille', 'soleil', 'onde', 'orbite']) {
  assets.set(`/media/${art}`, [`assets/${art}.png`, 'image/png']);
  assets.set(`/media/${art}/grand`, [`assets/${art}.png`, 'image/png']);
}

const { values } = parseArgs({ options: { port: { type: 'string', default: '8101' } } });
const port = Number(values.port);
if (!Number.isInteger(port) || port < 0 || port > 65535) throw new RangeError('Numéro de port invalide');

const db = createCatalogue();
const museum = catalogueRoutes(db, await startGuide());
let visitors = 0;

const page = /^\/(?:salles(?:\/[a-z-]+)?|objets(?:\/\d+)?|collections(?:\/[a-z-]+)?|expositions(?:\/[a-z-]+)?|visites|recherche)?$/;
const identifier = /^[a-z-]+$/;
const number = /^\d+$/;
const htmlType = 'text/html; charset=utf-8';
const jsonType = 'application/json; charset=utf-8';

function send(response, status, type, body, measured = true) {
  const payload = Buffer.isBuffer(body) ? body : Buffer.from(body);
  response.writeHead(status, { 'Content-Type': type, 'Content-Length': payload.length });
  if (measured) trackResponse(payload.length);
  response.end(payload);
}

function json(response, value, status = 200, measured = true) {
  send(response, status, jsonType, JSON.stringify(value), measured);
}

function result(response, value) {
  if (value === null) json(response, { error: 'Cette page du musée est introuvable.' }, 404);
  else json(response, value);
}

async function tourSelection(request) {
  const parts = [];
  let length = 0;
  for await (const chunk of request) {
    length += chunk.length;
    if (length <= 1024) parts.push(chunk);
  }
  if (length > 1024) return null;
  try {
    const data = JSON.parse(Buffer.concat(parts).toString('utf8'));
    return typeof data?.tour === 'string' && identifier.test(data.tour) ? data.tour : null;
  } catch {
    return null;
  }
}

const server = createServer(async (request, response) => {
  const { pathname, searchParams } = new URL(request.url, 'http://localhost');
  if (request.method === 'GET' && pathname === '/__metrics') return json(response, readMetrics(), 200, false);
  if (request.method === 'POST' && pathname === '/__metrics/reset') {
    resetMetrics();
    return json(response, { reset: true }, 200, false);
  }

  trackExchange(request);
  try {
    if (request.method === 'POST' && pathname === '/api/tours') {
      const slug = await tourSelection(request);
      if (!slug) return json(response, { error: 'Choisissez une visite.' }, 400);
      return result(response, await museum.guidedTour(slug));
    }
    if (request.method !== 'GET') return json(response, { error: 'Méthode non disponible.' }, 405);

    const asset = assets.get(pathname);
    if (asset) {
      const [file, type] = asset;
      return send(response, 200, type, await readFile(new URL(file, publicRoot)));
    }
    if (page.test(pathname)) {
      if (pathname === '/') visitors++;
      return send(response, 200, htmlType, readFileSync(new URL('index.html', publicRoot)));
    }

    if (pathname === '/api/visitors') return json(response, { visitors });
    if (pathname === '/api/rooms') return json(response, museum.roomDirectory());
    if (pathname === '/api/exhibits') return json(response, museum.cataloguePage());
    if (pathname === '/api/search') return json(response, museum.search((searchParams.get('q') ?? '').trim().slice(0, 80)));
    if (pathname === '/api/popular') return json(response, museum.popular());
    if (pathname === '/api/programme') return json(response, museum.programme());

    const [, api, resource, slug, extra] = pathname.split('/');
    if (api === 'api' && slug && extra === undefined) {
      if (resource === 'exhibits' && number.test(slug)) return result(response, await museum.exhibitDetail(Number(slug)));
      if (identifier.test(slug)) {
        if (resource === 'rooms') return result(response, museum.room(slug));
        if (resource === 'collections') return result(response, museum.collection(slug));
        if (resource === 'exhibitions') return result(response, museum.exhibition(slug));
      }
    }
    return result(response, null);
  } catch (error) {
    console.error(error.message);
    return json(response, { error: 'Le musée rencontre une interruption.' }, 500);
  }
});

server.listen(port, '127.0.0.1', () => {
  console.log(`Musée ouvert sur http://127.0.0.1:${server.address().port}`);
});
