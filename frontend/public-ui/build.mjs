import { build } from 'esbuild';
import { copyFile, cp, readFile, writeFile } from 'node:fs/promises';

await build({
  entryPoints: ['app.js', 'molecules.js'],
  bundle: true,
  format: 'esm',
  splitting: true,
  minify: true,
  outdir: 'dist',
  loader: { '.woff2': 'file', '.woff': 'file', '.ttf': 'file' },
});
const sidebar = await readFile('sidebar.html', 'utf8');
const pages = [['index.html', '/'], ['molecules.html', '/molecules']];
await Promise.all([
  ...pages.map(async ([file, path]) => {
    const template = await readFile(file, 'utf8');
    const pageSidebar = sidebar.replace(`<a href="${path}">`, `<a href="${path}" aria-current="page">`);
    await writeFile('dist/' + file, template.replace('<!-- sidebar -->', pageSidebar));
  }),
  ...['preferences.js', 'logo.webp'].map(
    (file) => copyFile(file, 'dist/' + file),
  ),
  cp('molecule-assets', 'dist/molecule-assets', { recursive: true }),
  copyFile('node_modules/3dmol/LICENSE', 'dist/3dmol-LICENSE.txt'),
]);
