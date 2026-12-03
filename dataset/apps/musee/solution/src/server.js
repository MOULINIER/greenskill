import { createServer } from 'node:http';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { parseArgs, promisify } from 'node:util';
import { gzip } from 'node:zlib';
import { createCatalogue } from './catalogue.js';
import { startGuide } from './guide.js';
import { catalogueRoutes } from './museum.js';
import { readMetrics, resetMetrics, trackExchange, trackResponse } from './instrumentation.js';

const publicRoot = new URL('./public/', import.meta.url);
const compress = promisify(gzip);
const htmlType = 'text/html; charset=utf-8';
const jsonType = 'application/json; charset=utf-8';
const assetFiles = new Map([
  ['/site.css', ['site.css', 'text/css; charset=utf-8']],
  ['/app.js', ['app.js', 'text/javascript; charset=utf-8']],
  ['/assets/dm-sans.woff2', ['assets/dm-sans.woff2', 'font/woff2']],
  ['/media/hero', ['assets/hero.png', 'image/png']],
]);
for (const art of ['feuille', 'soleil', 'onde', 'orbite']) {
  assetFiles.set(`/media/${art}`, [`assets/${art}-carte.png`, 'image/png']);
  assetFiles.set(`/media/${art}/grand`, [`assets/${art}.png`, 'image/png']);
}

const { values } = parseArgs({ options: { port: { type: 'string', default: '8101' } } });
const port = Number(values.port);
if (!Number.isInteger(port) || port < 0 || port > 65535) throw new RangeError('Numéro de port invalide');

async function loadAsset(file, type) {
  const body = await readFile(new URL(file, publicRoot));
  const hash = createHash('sha256').update(body).digest('hex');
  const packed = type.startsWith('text/') ? await compress(body) : null;
  return { type, body, packed, tag: `W/"${hash}"` };
}
const assets = new Map(await Promise.all([...assetFiles].map(async ([route, entry]) => [route, await loadAsset(...entry)])));
const template = await loadAsset('index.html', htmlType);
const db = createCatalogue();
const museum = catalogueRoutes(db, await startGuide());
let visitors = 0;

const page = /^\/(?:salles(?:\/[a-z-]+)?|objets(?:\/\d+)?|collections(?:\/[a-z-]+)?|expositions(?:\/[a-z-]+)?|visites|recherche)?$/;
const identifier = /^[a-z-]+$/;
const number = /^\d+$/;

function takesGzip(request) {
  const quality = new Map();
  for (const encoding of (request.headers['accept-encoding'] ?? '').split(',')) {
    const [name, ...parameters] = encoding.trim().toLowerCase().split(';');
    const q = parameters.map(parameter => parameter.trim()).find(parameter => parameter.startsWith('q='));
    quality.set(name.trim(), q ? Number(q.slice(2)) : 1);
  }
  return (quality.get('gzip') ?? quality.get('*') ?? 0) > 0;
}

function send(response, status, type, payload, headers, measured = true) {
  response.writeHead(status, { ...headers, 'Content-Type': type, 'Content-Length': payload.length });
  if (measured) trackResponse(payload.length);
  response.end(payload);
}

function sendAsset(request, response, asset, cacheControl) {
  const { type, body, packed, tag } = asset;
  const headers = { 'Cache-Control': cacheControl, ETag: tag };
  if (packed) headers.Vary = 'Accept-Encoding';
  const validators = (request.headers['if-none-match'] ?? '').split(',').map(value => value.trim());
  if (validators.includes('*') || validators.includes(tag) || validators.includes(tag.slice(2))) {
    response.writeHead(304, headers).end();
    return;
  }
  const zipped = packed && takesGzip(request);
  if (zipped) headers['Content-Encoding'] = 'gzip';
  send(response, 200, type, zipped ? packed : body, headers);
}

async function json(request, response, value, status = 200, measured = true) {
  const body = Buffer.from(JSON.stringify(value));
  const stable = request.method === 'GET' && request.url.startsWith('/api/') && request.url.split('?')[0] !== '/api/visitors';
  const headers = { 'Cache-Control': status === 200 && stable ? 'public, max-age=120' : 'no-store' };
  if (measured) headers.Vary = 'Accept-Encoding';
  const zipped = measured && body.length >= 512 && takesGzip(request);
  if (zipped) headers['Content-Encoding'] = 'gzip';
  send(response, status, jsonType, zipped ? await compress(body) : body, headers, measured);
}

function result(request, response, value) {
  if (value === null) return json(request, response, { error: 'Cette page du musée est introuvable.' }, 404);
  return json(request, response, value);
}

function parameter(raw, fallback, min, max) {
  if (!raw || !number.test(raw)) return fallback;
  return Math.min(max, Math.max(min, Number(raw)));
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
  if (request.method === 'GET' && pathname === '/__metrics') return json(request, response, readMetrics(), 200, false);
  if (request.method === 'POST' && pathname === '/__metrics/reset') {
    resetMetrics();
    return json(request, response, { reset: true }, 200, false);
  }

  trackExchange(request);
  try {
    if (request.method === 'POST' && pathname === '/api/tours') {
      const slug = await tourSelection(request);
      if (!slug) return await json(request, response, { error: 'Choisissez une visite.' }, 400);
      return await result(request, response, await museum.guidedTour(slug));
    }
    if (request.method !== 'GET') return await json(request, response, { error: 'Méthode non disponible.' }, 405);

    const asset = assets.get(pathname);
    if (asset) return sendAsset(request, response, asset, 'public, max-age=3600');
    if (page.test(pathname)) {
      if (pathname === '/') visitors++;
      return sendAsset(request, response, template, 'no-cache');
    }

    if (pathname === '/api/visitors') return await json(request, response, { visitors });
    if (pathname === '/api/rooms') return await json(request, response, museum.roomDirectory());
    if (pathname === '/api/exhibits') {
      const offset = parameter(searchParams.get('offset'), 0, 0, 12_000_000);
      const limit = parameter(searchParams.get('limit'), 12, 1, 48);
      return await json(request, response, museum.cataloguePage(offset, limit));
    }
    if (pathname === '/api/search') return await json(request, response, museum.search((searchParams.get('q') ?? '').trim().slice(0, 80)));
    if (pathname === '/api/popular') return await json(request, response, museum.popular());
    if (pathname === '/api/programme') return await json(request, response, museum.programme());

    const [, api, resource, slug, extra] = pathname.split('/');
    if (api === 'api' && slug && extra === undefined) {
      if (resource === 'exhibits' && number.test(slug)) return await result(request, response, await museum.exhibitDetail(Number(slug)));
      if (identifier.test(slug)) {
        if (resource === 'rooms') return await result(request, response, museum.room(slug));
        if (resource === 'collections') return await result(request, response, museum.collection(slug));
        if (resource === 'exhibitions') return await result(request, response, museum.exhibition(slug));
      }
    }
    return await result(request, response, null);
  } catch (error) {
    console.error(error.message);
    return json(request, response, { error: 'Le musée rencontre une interruption.' }, 500);
  }
});

server.listen(port, '127.0.0.1', () => {
  console.log(`Musée ouvert sur http://127.0.0.1:${server.address().port}`);
});
