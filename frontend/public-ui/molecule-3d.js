import mol from '3dmol';

const elements = { H: 'Hydrogen', C: 'Carbon', N: 'Nitrogen', O: 'Oxygen', P: 'Phosphorus' };
const atomHint = 'Drag to rotate. Hover or tap an atom to identify it.';

export function createStructureViewer(container, atomStatus, controls) {
  const viewer = mol.createViewer(container, { backgroundColor: '#e8eef4' });
  if (!viewer) throw new Error('WebGL unavailable');

  let initialView;
  let selectedAtom;
  let hoveredAtom;

  function showAtom() {
    const atom = hoveredAtom ?? selectedAtom;
    const symbol = atom?.elem;
    atomStatus.textContent = symbol ? `${elements[symbol] ?? symbol} (${symbol})` : atomHint;
  }

  function resize() {
    if (container.clientWidth && container.clientHeight) viewer.resize();
  }
  new ResizeObserver(resize).observe(container);

  const actions = {
    'turn-left': () => viewer.rotate(20, 'vy'),
    'turn-right': () => viewer.rotate(-20, 'vy'),
    'zoom-in': () => viewer.zoom(1.2),
    'zoom-out': () => viewer.zoom(1 / 1.2),
    reset: () => {
      viewer.setView(initialView);
      selectedAtom = hoveredAtom = undefined;
      showAtom();
    },
  };
  controls.addEventListener('click', (event) => {
    actions[event.target.closest('button')?.dataset.action]?.();
    viewer.render();
  });

  return {
    resize,
    load(sdf) {
      selectedAtom = hoveredAtom = undefined;
      viewer.removeAllModels();
      const model = viewer.addModel(sdf, 'sdf', { keepH: true });
      if (!model.selectedAtoms({}).length) throw new Error('Structure unavailable');
      viewer.setStyle({}, { stick: { radius: 0.15 }, sphere: { scale: 0.28 } });
      viewer.setClickable({}, true, (atom) => {
        selectedAtom = atom;
        showAtom();
      });
      viewer.setHoverable({}, true, (atom) => {
        hoveredAtom = atom;
        showAtom();
      }, () => {
        hoveredAtom = undefined;
        showAtom();
      });
      viewer.resize();
      viewer.zoomTo();
      initialView = viewer.getView();
      viewer.render();
      showAtom();
    },
  };
}
