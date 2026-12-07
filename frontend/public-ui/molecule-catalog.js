const entries = [
  [5793, 'D-Glucose', 'C6H12O6', ['glucose', 'dextrose'], 'Look for the oxygen atom inside the ring. Open D-fructose to compare how the atoms are connected.'],
  [5984, 'D-Fructose', 'C6H12O6', ['fructose'], 'Compare this structure with D-glucose. The formula is the same, but the atoms are connected differently.'],
  [962, 'Water', 'H2O', ['h2o'], 'Rotate the model to see the bent arrangement of the two hydrogen atoms around oxygen.'],
  [280, 'Carbon dioxide', 'CO2', ['co2'], 'The oxygen atoms sit on opposite sides of the central carbon in a straight line.'],
  [5957, 'ATP', 'C10H16N5O13P3', ['adenosine triphosphate'], 'Find the chain of three phosphate groups attached to the sugar.'],
  [297, 'Methane', 'CH4', ['ch4'], 'Four hydrogen atoms surround carbon in a tetrahedron. Rotate the model to see that they are not in one plane.'],
  [241, 'Benzene', 'C6H6', [], 'Notice the flat six-carbon ring, with one hydrogen attached to each carbon.'],
  [190, 'Adenine', 'C5H5N5', [], 'Look for two joined rings. Adenine is one of the two purine bases in DNA.', ['dna base', 'purine']],
  [1135, 'Thymine', 'C5H6N2O2', [], 'Find the single ring and the methyl group attached to it.', ['dna base', 'pyrimidine']],
  [764, 'Guanine', 'C5H5N5O', [], 'Compare its two joined rings with adenine. Guanine also has an oxygen attached to one ring.', ['dna base', 'purine']],
  [597, 'Cytosine', 'C4H5N3O', [], 'Notice that cytosine, like thymine, has only one ring.', ['dna base', 'pyrimidine']],
  [750, 'Glycine', 'C2H5NO2', [], 'Look at the central carbon. Glycine has a hydrogen as its side chain.', ['amino acid']],
  [5950, 'L-Alanine', 'C3H7NO2', ['alanine'], 'Compare it with glycine. Alanine has a methyl group as its side chain.', ['amino acid']],
  [6287, 'L-Valine', 'C5H11NO2', ['valine'], 'Look for the fork in the carbon side chain.', ['amino acid']],
];

export const molecules = entries.map(([cid, name, formula, aliases, note, topics = []]) => ({
  cid, name, formula, aliases, note, topics,
  source: {
    credit: 'PubChem, National Center for Biotechnology Information (NCBI)',
    url: `https://pubchem.ncbi.nlm.nih.gov/compound/${cid}`,
    licence: 'Public domain (US) for NCBI-generated diagrams and conformers',
    licenceUrl: 'https://www.ncbi.nlm.nih.gov/home/about/policies/',
  },
}));

export function findMolecules(query) {
  const term = query.toLowerCase().trim().replace(/^cid\s*:?\s*(?=\d)/, '');
  if (/^\d+$/.test(term)) return molecules.filter(({ cid }) => cid === Number(term));
  return molecules.filter(({ name, formula, aliases, topics }) =>
    [name, formula, ...aliases, ...topics].some((value) => value.toLowerCase().includes(term)),
  );
}

const wordCharacter = '[\\p{L}\\p{N}_]';
const mentionPatterns = molecules.map((molecule) => {
  const names = [molecule.name, ...molecule.aliases].map((name) =>
    name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/ /g, '\\s+'),
  );
  // A bare alias can match, except as part of a different D/L form.
  const pattern = new RegExp(`(?<!${wordCharacter}|[DL]-)(?:${names.join('|')})(?!${wordCharacter})`, 'iu');
  return { molecule, pattern };
});

export function findMentionedMolecules(text) {
  const normalized = text.normalize('NFKC').replace(/[‐‑‒–—−]/g, '-');
  return mentionPatterns
    .map(({ molecule, pattern }) => ({ molecule, index: normalized.search(pattern) }))
    .filter(({ index }) => index !== -1)
    .sort((first, second) => first.index - second.index)
    .map(({ molecule }) => molecule);
}

export function moleculeViewerPath(cid, mode) {
  const query = new URLSearchParams({ cid });
  if (mode) query.set('mode', mode);
  return `/molecules?${query}`;
}
