import './styles.css';
import './molecules.css';
import './sidebar.js';
import { findMolecules, molecules, moleculeViewerPath } from './molecule-catalog.js';
import available3D from './molecule-assets/available-3d.json';

const $ = (id) => document.getElementById('molecule-' + id);
const asset = (cid, extension) => `/assets/molecule-assets/${cid}.${extension}`;
const desktop = matchMedia('(min-width: 780px)');
const validModes = ['2d', '3d', 'both'];
const select = $('choice');
const diagram = $('diagram');
const controls = $('controls');
let selected;
let savedMode;
let requestedMode;
let viewer;
let loadedCID;
let viewRequest = 0;

try {
  const saved = sessionStorage.getItem('bioverse-molecule-view');
  if (validModes.includes(saved)) savedMode = saved;
} catch {
  // Use the screen-width default when storage is unavailable.
}

function showOptions(results, placeholder = '') {
  const options = results.map(({ cid, name }) => new Option(`${name} (CID ${cid})`, cid));
  if (placeholder) options.unshift(new Option(placeholder, '', true, true));
  select.replaceChildren(...options);
}

function showMolecule(molecule, updateURL = true) {
  selected = molecule;
  select.value = molecule.cid;
  if (updateURL && new URLSearchParams(location.search).get('cid') !== String(molecule.cid)) {
    history.pushState(null, '', moleculeViewerPath(molecule.cid));
  }
  $('name').textContent = molecule.name;
  $('formula').textContent = molecule.formula.replace(/\d/g, (digit) => '₀₁₂₃₄₅₆₇₈₉'[digit]);
  $('id').textContent = 'CID ' + molecule.cid;
  $('source').href = molecule.source.url;
  diagram.alt = `2D structure of ${molecule.name}`;
  $('image-error').hidden = true;
  diagram.hidden = false;
  diagram.src = asset(molecule.cid, 'png');
  $('note').textContent = molecule.note;

  const compare = $('compare');
  const other = molecules.find(({ cid }) => cid === ({ 5793: 5984, 5984: 5793 }[molecule.cid]));
  compare.hidden = !other;
  if (other) {
    compare.href = moleculeViewerPath(other.cid);
    compare.textContent = `Open ${other.name}`;
  }

  const licence = document.createElement('a');
  licence.href = molecule.source.licenceUrl;
  licence.textContent = molecule.source.licence;
  $('credit').replaceChildren(molecule.source.credit + ' · ', licence);
  renderMode();
}

function loadFromURL() {
  const query = new URLSearchParams(location.search);
  const cid = query.get('cid');
  const match = molecules.find((item) => String(item.cid) === cid);
  const mode = query.get('mode');
  requestedMode = match && validModes.includes(mode) ? mode : savedMode;
  showOptions(molecules);
  $('query').value = '';
  $('search-status').textContent = cid && !match ? 'That ID isn’t in the study collection.' : '';
  showMolecule(match ?? molecules[0], false);
}

async function renderMode() {
  const request = ++viewRequest;
  const cid = selected.cid;
  const available = available3D.includes(cid);
  const mode = available ? requestedMode ?? (desktop.matches ? 'both' : '2d') : '2d';
  for (const input of $('modes').querySelectorAll('input')) {
    input.checked = input.value === mode;
    input.disabled = !available && input.value !== '2d';
  }
  $('2d').hidden = mode === '3d';
  $('3d').hidden = mode === '2d';
  $('panels').classList.toggle('is-both', mode === 'both');
  $('view-status').textContent = available ? '' : '3D not available for this structure.';
  if (mode === '2d') return;

  if (loadedCID === cid && viewer) {
    $('canvas').style.visibility = '';
    controls.hidden = false;
    viewer.resize();
    return;
  }

  controls.hidden = true;
  $('canvas').style.visibility = 'hidden';
  $('view-status').textContent = 'Loading the 3D structure…';
  try {
    const [library, response] = await Promise.all([
      import('./molecule-3d.js'),
      fetch(asset(cid, 'sdf'), { signal: AbortSignal.timeout(10000) }),
    ]);
    if (!response.ok) throw new Error('Structure unavailable');
    const sdf = await response.text();
    if (request !== viewRequest) return;
    $('canvas').style.visibility = '';
    viewer ??= library.createStructureViewer($('canvas'), $('atom'), controls);
    loadedCID = undefined;
    viewer.load(sdf);
    loadedCID = cid;
    controls.hidden = false;
    $('view-status').textContent = '';
  } catch {
    if (request !== viewRequest) return;
    $('2d').hidden = false;
    $('3d').hidden = true;
    $('panels').classList.remove('is-both');
    $('modes').querySelector('[value="2d"]').checked = true;
    $('view-status').textContent = '3D couldn’t load on this device. The 2D diagram is shown.';
  }
}

$('search').addEventListener('submit', (event) => {
  event.preventDefault();
  const query = $('query').value.trim();
  const results = findMolecules(query);
  const status = $('search-status');
  if (!query) {
    showOptions(molecules);
    select.value = selected.cid;
    status.textContent = '';
  } else if (results.length === 1) {
    showOptions(molecules);
    showMolecule(results[0]);
    status.textContent = '';
  } else if (results.length > 1) {
    showOptions(results, 'Choose a match');
    status.textContent = `${results.length} matches. Choose a molecule from the list.`;
    select.focus();
  } else {
    showOptions(molecules);
    select.value = selected.cid;
    status.textContent = 'No molecule found in this collection. Try another name or ID.';
  }
});

select.addEventListener('change', () => {
  const match = molecules.find(({ cid }) => String(cid) === select.value);
  if (!match) return;
  showOptions(molecules);
  $('search-status').textContent = '';
  showMolecule(match);
});

$('modes').addEventListener('change', (event) => {
  requestedMode = savedMode = event.target.value;
  if (new URLSearchParams(location.search).has('mode')) {
    history.replaceState(null, '', moleculeViewerPath(selected.cid));
  }
  try {
    sessionStorage.setItem('bioverse-molecule-view', requestedMode);
  } catch {
    // The selection still works on this page.
  }
  renderMode();
});

diagram.addEventListener('error', () => {
  diagram.hidden = true;
  $('image-error').hidden = false;
});
desktop.addEventListener('change', () => {
  if (!requestedMode) renderMode();
});
window.addEventListener('popstate', loadFromURL);
loadFromURL();
