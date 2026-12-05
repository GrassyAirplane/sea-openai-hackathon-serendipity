import { fileURLToPath } from 'node:url';
process.env.INTERVIEW_DATA=fileURLToPath(new URL('../.sia-data/',import.meta.url));
process.env.PORT='8787';
await import('../../zoe/agent/server.mjs');
