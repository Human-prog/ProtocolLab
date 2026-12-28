import { copyFile, mkdir } from 'node:fs/promises';

// Keep the packaged standalone entry point in sync with its authored source.
const source = new URL('../public/workbench.html', import.meta.url);
const packaged = new URL('../../backend/app/dist/', import.meta.url);
await mkdir(packaged, { recursive: true });
await copyFile(source, new URL('index.html', packaged));
await copyFile(source, new URL('workbench.html', packaged));
