import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { mkdtemp, readFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

test('guide → consent → adaptive interview → edited approval → durable personal context', { timeout: 15000 }, async () => {
  const data = await mkdtemp(join(tmpdir(), 'interview-test-'));
  const server = spawn(process.execPath, ['server.mjs'], {
    env: { ...process.env, PORT: '0', INTERVIEW_DATA: data, OPENAI_API_KEY: '', KYLE_INTERVIEW_URL: '' }
  });
  try {
    const [line] = await Promise.race([
      once(server.stdout, 'data'),
      once(server, 'exit').then(([code]) => { throw new Error('Server exited before startup (' + code + ').'); })
    ]);
    const url = String(line).trim().split('app: ')[1];
    const api = async (path, body, expected = 200) => {
      const res = await fetch(url + '/api/' + path, body === undefined ? {} : {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body)
      });
      assert.equal(res.status, expected);
      return res.json();
    };
    assert.match(await (await fetch(url)).text(), /Question guide/);
    assert.equal((await fetch(url + '/app.js')).status, 200);
    await api('guide', { guide: 'intent | What brings you here?\nfuture | Where do you want to live?' });
    await api('start', { consent: false }, 400);
    const a = await api('start', { consent: true });
    const b = await api('start', { consent: true });
    assert.notEqual(a.personId, b.personId);
    assert.equal(a.question, 'What brings you here?');
    await api('guide', { guide: 'A changed guide for new interviews' });
    const turn = await api('turn', { id: a.id, answer: 'I must stay close to my family.' });
    assert.match(turn.question, /rule out/);
    assert.equal((await api('turn', { id: a.id, answer: '' })).question, 'Where do you want to live?');
    const { draft } = await api('review', { id: a.id });
    assert.equal(draft.agentId, a.personId);
    assert.equal(draft.evidence.length, 1);
    assert.equal((await api('review', { id: b.id })).draft.evidence.length, 0);
    await api('approve', { id: a.id, brief: 'broken JSON' }, 400);
    const { record } = await api('approve', {
      id: a.id, brief: JSON.stringify({ ...draft, requirements: ['Stay close to family'] })
    });
    const stored = JSON.parse(await readFile(join(data, a.personId + '.json'), 'utf8'));
    assert.deepEqual(stored, record);
    assert.deepEqual(stored.transcript.map(turn => turn.answer), ['I must stay close to my family.', '']);
    assert.equal(stored.selfie, null);
    await api('turn', { id: a.id, answer: 'late turn' }, 404);
  } finally {
    if (server.exitCode === null && server.signalCode === null) {
      const exit = once(server, 'exit');
      server.kill();
      await exit;
    }
    await rm(data, { recursive: true, force: true });
  }
});
