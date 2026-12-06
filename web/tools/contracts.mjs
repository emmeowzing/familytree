import { readFile, writeFile } from 'node:fs/promises';
import { compile } from 'json-schema-to-typescript';

// The Python attrs model owns this contract; the browser's types are generated.
console.error('INFO Generating website types from the validated archive schema');
const schema = JSON.parse(await readFile(new URL('../public/data/schema.json', import.meta.url), 'utf8'));
await writeFile(new URL('../src/archive.generated.d.ts', import.meta.url), await compile(schema, 'WebArchive', {
  bannerComment: '/* Generated from scripts.website.models. Run npm run contract; do not edit. */',
  unreachableDefinitions: true,
}));
console.error('INFO Website type contract generated');
