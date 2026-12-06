import { createRoot } from 'react-dom/client';
import { Ajv2020 } from 'ajv/dist/2020';
import type { WebArchive } from './archive.generated';
import { App } from './App';
import './styles.css';

const root = createRoot(document.getElementById('root')!);
root.render(<div className="loading-screen"><div className="loading-mark">K</div><h1>Opening the family archive</h1><p>Gathering people, connections and records...</p></div>);

// Validate downloaded static bytes against the same model-derived build contract.
void Promise.all(['data/archive.json', 'data/schema.json'].map(async path => {
  const response = await fetch(new URL(path, document.baseURI));
  if (!response.ok) throw new Error('The archive could not be loaded');
  return response.json() as Promise<unknown>;
})).then(([archive, schema]) => {
  if (!schema || typeof schema !== 'object') throw new Error('The archive contract is missing');
  const validate = new Ajv2020({ strict: false }).compile<WebArchive>(schema);
  if (!validate(archive) || !archive.people.length) throw new Error('The archive did not pass its integrity checks');
  root.render(<App archive={archive} />);
}).catch(error => root.render(<div className="loading-screen" role="alert"><h1>The archive is unavailable</h1><p>{error instanceof Error ? error.message : 'Please try again.'}</p><button onClick={() => window.location.reload()}>Try again</button></div>));
