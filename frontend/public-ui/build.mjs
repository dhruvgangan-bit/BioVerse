import { build } from 'esbuild';
import { copyFile } from 'node:fs/promises';

await build({
  entryPoints: ['app.js'],
  bundle: true,
  format: 'esm',
  minify: true,
  outdir: 'dist',
  loader: { '.woff2': 'file', '.woff': 'file', '.ttf': 'file' },
});
await Promise.all(['index.html', 'preferences.js', 'logo.webp'].map(
  (file) => copyFile(file, 'dist/' + file),
));
