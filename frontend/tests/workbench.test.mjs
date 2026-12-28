import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { JSDOM } from 'jsdom';

const html = readFileSync(new URL('../public/workbench.html', import.meta.url), 'utf8');

function fixture(protocol, request, fault = false) {
  const signal = protocol === 'uart' ? 'TX' : protocol === 'i2c' ? 'SDA' : 'MOSI';
  return {
    simulationId: fault ? 'fault-run' : 'original-run', protocol, config: request,
    timing: { totalDuration: 0.001 },
    decoded: { hex: '48 69', binary: '01001000 01101001', ascii: 'Hi' },
    events: [
      { eventId: 'first', timestamp: 0, signalName: signal, signalValue: false, eventType: 'startBit', bitIndex: null },
      { eventId: 'second', timestamp: 0.00025, signalName: signal, signalValue: true, eventType: 'dataBit', bitIndex: 0 },
    ],
    appliedFault: fault ? { faultType: 'stopBitLow', description: 'Stop bit held low' } : null,
  };
}

function setup() {
  const calls = [];
  let original;
  const dom = new JSDOM(html, {
    url: 'http://localhost:8000/workbench.html', runScripts: 'dangerously',
    beforeParse(window) {
      window.fetch = async (url, init) => {
        const body = init.body ? JSON.parse(init.body) : null;
        calls.push({ url, body });
        let result = { status: 'ok' };
        if (url.endsWith('/simulate')) result = original = fixture(body.protocol, body);
        if (url.endsWith('/fault')) result = fixture(original.protocol, original.config, true);
        if (url.endsWith('/diagnose')) result = { diagnostics: [] };
        return { ok: true, json: async () => result };
      };
    },
  });
  const document = dom.window.document;
  const tick = () => new Promise(resolve => setImmediate(resolve));
  const run = async () => { document.getElementById('configuration').dispatchEvent(new dom.window.Event('submit', { cancelable: true })); await tick(); };
  return { dom, document, calls, tick, run };
}

test('payload edits reach the API and intervals use actual timestamps', async () => {
  const app = setup();
  try {
    app.document.getElementById('payload').value = 'OK';
    await app.run();
    assert.equal(app.calls.find(call => call.url.endsWith('/simulate')).body.payload, '4f 4b');
    const svg = app.document.getElementById('waveform');
    assert.equal(svg.hasAttribute('hidden'), false);
    const intervals = svg.querySelectorAll('.hit');
    assert.equal(intervals.length, 2);
    assert.equal(Number(intervals[1].getAttribute('width')) / Number(intervals[0].getAttribute('width')), 3);
    intervals[1].dispatchEvent(new app.dom.window.Event('focus'));
    assert.match(app.document.getElementById('inspection').textContent, /250 µs/);
  } finally { app.dom.window.close(); }
});

for (const protocol of ['i2c', 'spi']) {
  test(`${protocol} tab selects the correct API and clears previous capture`, async () => {
    const app = setup();
    try {
      await app.run();
      app.document.querySelector(`[data-protocol="${protocol}"]`).click();
      assert.equal(app.document.getElementById('waveform').hasAttribute('hidden'), true);
      assert.equal(app.document.getElementById('apply-fault').disabled, true);
      await app.run();
      const request = app.calls.find(call => call.url === `/api/v1/${protocol}/simulate`);
      assert.deepEqual(request.body.config.dataBytes, [72, 105]);
      assert.match(app.document.getElementById('capture-description').textContent, new RegExp(protocol === 'i2c' ? 'I²C' : 'SPI'));
    } finally { app.dom.window.close(); }
  });
}

test('faults reference the original run and restore never resimulates edited inputs', async () => {
  const app = setup();
  try {
    await app.run();
    app.document.getElementById('apply-fault').click(); await app.tick();
    assert.equal(app.calls.find(call => call.url.endsWith('/fault')).body.simulationId, 'original-run');
    app.document.getElementById('payload').value = 'Changed';
    app.document.getElementById('reset').click(); await app.tick();
    assert.equal(app.calls.filter(call => call.url.endsWith('/simulate')).length, 1);
    assert.equal(app.calls.at(-1).body.simulationId, 'original-run');
    assert.equal(app.document.getElementById('reset').disabled, true);
  } finally { app.dom.window.close(); }
});

test('invalid bytes remain a visible error and do not call the simulation API', async () => {
  const app = setup();
  try {
    app.document.getElementById('format').value = 'hex';
    app.document.getElementById('payload').value = '<script>';
    await app.run();
    assert.equal(app.calls.some(call => call.url.endsWith('/simulate')), false);
    assert.equal(app.document.getElementById('error').hidden, false);
    assert.match(app.document.getElementById('error').textContent, /hex bytes/);
    assert.equal(app.document.getElementById('simulate').disabled, false);
  } finally { app.dom.window.close(); }
});

test('I²C read controls send the read count without transmitting disabled payload', async () => {
  const app = setup();
  try {
    app.document.querySelector('[data-protocol="i2c"]').click();
    const direction = app.document.getElementById('direction');
    direction.value = 'read'; direction.dispatchEvent(new app.dom.window.Event('change'));
    assert.equal(app.document.getElementById('payload').disabled, true);
    app.document.getElementById('read-count').value = '4';
    await app.run();
    const request = app.calls.find(call => call.url.endsWith('/simulate'));
    assert.equal(request.body.config.numBytesToRead, 4);
    assert.deepEqual(request.body.config.dataBytes, []);
  } finally { app.dom.window.close(); }
});
