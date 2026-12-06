import { mkdir, writeFile } from 'node:fs/promises';
import { setTimeout as delay } from 'node:timers/promises';
import { molecules } from './molecule-catalog.js';

const directory = new URL('./molecule-assets/', import.meta.url);
await mkdir(directory, { recursive: true });

async function getAsset(url) {
  for (let attempt = 0; attempt < 3; attempt++) {
    await delay(350 * (attempt + 1));
    const response = await fetch(url, { signal: AbortSignal.timeout(25000) });
    if (response.status !== 429 && response.status < 500) return response;
    await response.body?.cancel();
  }
  throw new Error(`PubChem temporarily unavailable: ${url}`);
}

const available3D = [];
for (const { cid } of molecules) {
  const base = `https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/${cid}`;
  const image = await getAsset(`${base}/PNG?image_size=large`);
  if (!image.ok || !image.headers.get('content-type')?.startsWith('image/png')) {
    throw new Error(`Could not fetch the 2D diagram for CID ${cid}: HTTP ${image.status}`);
  }
  await writeFile(new URL(`${cid}.png`, directory), new Uint8Array(await image.arrayBuffer()));

  const model = await getAsset(`${base}/SDF?record_type=3d`);
  if (model.status === 404) {
    await model.body?.cancel();
    console.log(`CID ${cid}: 2D only`);
    continue;
  }
  if (!model.ok) throw new Error(`Could not fetch the 3D structure for CID ${cid}: HTTP ${model.status}`);
  const sdf = await model.text();
  if (sdf.split(/\r?\n/, 1)[0].trim() !== String(cid) || !sdf.includes('> <PUBCHEM_COMPOUND_CID>') || !sdf.includes('$$$$')) {
    throw new Error(`Unexpected 3D record for CID ${cid}`);
  }
  await writeFile(new URL(`${cid}.sdf`, directory), sdf);
  available3D.push(cid);
  console.log(`CID ${cid}: verified 2D and 3D records`);
}

await writeFile(new URL('available-3d.json', directory), JSON.stringify(available3D) + '\n');
