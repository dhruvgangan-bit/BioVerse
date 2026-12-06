const entries = [
  [5793, 'D-Glucose', 'C6H12O6', ['glucose', 'dextrose'], 'Look for the oxygen atom inside the ring. Open D-fructose to compare how the atoms are connected.'],
  [5984, 'D-Fructose', 'C6H12O6', ['fructose'], 'Compare this structure with D-glucose. The formula is the same, but the atoms are connected differently.'],
  [962, 'Water', 'H2O', ['h2o'], 'Rotate the model to see the bent arrangement of the two hydrogen atoms around oxygen.'],
  [280, 'Carbon dioxide', 'CO2', ['co2'], 'The oxygen atoms sit on opposite sides of the central carbon in a straight line.'],
  [5957, 'ATP', 'C10H16N5O13P3', ['adenosine triphosphate'], 'Find the chain of three phosphate groups attached to the sugar.'],
  [297, 'Methane', 'CH4', ['ch4'], 'Four hydrogen atoms surround carbon in a tetrahedron. Rotate the model to see that they are not in one plane.'],
  [241, 'Benzene', 'C6H6', [], 'Notice the flat six-carbon ring, with one hydrogen attached to each carbon.'],
  [190, 'Adenine', 'C5H5N5', ['dna base', 'purine'], 'Look for two joined rings. Adenine is one of the two purine bases in DNA.'],
  [1135, 'Thymine', 'C5H6N2O2', ['dna base', 'pyrimidine'], 'Find the single ring and the methyl group attached to it.'],
  [764, 'Guanine', 'C5H5N5O', ['dna base', 'purine'], 'Compare its two joined rings with adenine. Guanine also has an oxygen attached to one ring.'],
  [597, 'Cytosine', 'C4H5N3O', ['dna base', 'pyrimidine'], 'Notice that cytosine, like thymine, has only one ring.'],
  [750, 'Glycine', 'C2H5NO2', ['amino acid'], 'Look at the central carbon. Glycine has a hydrogen as its side chain.'],
  [5950, 'L-Alanine', 'C3H7NO2', ['alanine', 'amino acid'], 'Compare it with glycine. Alanine has a methyl group as its side chain.'],
  [6287, 'L-Valine', 'C5H11NO2', ['valine', 'amino acid'], 'Look for the fork in the carbon side chain.'],
];

export const molecules = entries.map(([cid, name, formula, aliases, note]) => ({
  cid, name, formula, aliases, note,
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
  return molecules.filter(({ name, formula, aliases }) =>
    [name, formula, ...aliases].some((value) => value.toLowerCase().includes(term)),
  );
}
