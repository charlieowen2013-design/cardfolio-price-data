// Downloads Cardmarket's daily price guide and singles catalogue for each configured game.
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { slimGuide, slimProducts } from './lib.mjs';
const BASE = 'https://downloads.s3.cardmarket.com/productCatalog';
const games = JSON.parse(await readFile(new URL('../games.json', import.meta.url), 'utf8'));
const outDir = new URL('../data/', import.meta.url);
async function getJson(url) {
  const res = await fetch(url, { headers: { 'User-Agent': 'cardfolio-price-relay/1.0', Accept: 'application/json' } });
  if (!res.ok) throw new Error(`${url} -> HTTP ${res.status}`);
  return res.json();
}
const manifest = { generatedAt: new Date().toISOString(), games: {} };
let failed = 0;
for (const [key, game] of Object.entries(games)) {
  try {
    const rawGuide = await getJson(`${BASE}/priceGuide/price_guide_${game.idGame}.json`);
    const rawProducts = await getJson(`${BASE}/productList/products_singles_${game.idGame}.json`);
    const guide = slimGuide(rawGuide), products = slimProducts(rawProducts);
    const dir = new URL(`${key}/`, outDir);
    await mkdir(dir, { recursive: true });
    const sourceCreatedAt = rawGuide.createdAt ?? null;
    await writeFile(new URL('latest.json', dir), JSON.stringify({ ...guide, sourceCreatedAt, generatedAt: manifest.generatedAt }));
    await writeFile(new URL('products.json', dir), JSON.stringify(products));
    manifest.games[key] = { ok: true, idGame: game.idGame, prices: guide.rows.length, products: products.rows.length, sourceCreatedAt };
    console.log(`${key}: ${guide.rows.length} priced, ${products.rows.length} products`);
  } catch (error) {
    failed++;
    manifest.games[key] = { ok: false, error: String(error.message ?? error) };
    console.error(`${key}: FAILED ${error.message ?? error}`);
  }
}
await mkdir(outDir, { recursive: true });
await writeFile(new URL('manifest.json', outDir), JSON.stringify(manifest, null, 2));
process.exit(failed ? 1 : 0);
