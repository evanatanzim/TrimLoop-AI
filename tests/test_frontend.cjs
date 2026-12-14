const assert = require('node:assert/strict');
const {test} = require('node:test');
const fs = require('node:fs');
const vm = require('node:vm');

function loadApp() {
  const elements = new Map();
  const document = {
    getElementById(id) {
      if (!elements.has(id)) elements.set(id, {addEventListener() {}, append(node) { this.child = node; }});
      return elements.get(id);
    },
    querySelectorAll() { return []; },
    createElement() { return {}; },
  };
  const app = {document, window: {location: {origin: 'http://test'}}};
  vm.createContext(app);
  vm.runInContext(fs.readFileSync('frontend/app.js', 'utf8'), app);
  return app;
}

test('chat removes common Markdown and keeps content', () => {
  const app = loadApp();
  assert.equal(app.plainReply('## Stock\n**Available:** `12000`\n* Confirm __approval__'),
    'Stock\nAvailable: 12000\n- Confirm approval');
  assert.equal(app.plainReply('[Policy](https://example.com)'), 'Policy (https://example.com)');
  assert.equal(app.plainReply('*Confirm* _approval_. BTN_001 2 * 3'), 'Confirm approval. BTN_001 2 * 3');
  assert.equal(app.plainReply('| Item | Quantity |\n| --- | ---: |\n| Button | 12000 |'),
    'Item  Quantity\n\nButton  12000');
});

test('chat uses textContent for untrusted replies and leaves user text unchanged', () => {
  const app = loadApp();
  const attack = '<img src=x onerror=alert(1)>';
  app.addMessage('assistant', '**Stock** ' + attack);
  const node = app.document.getElementById('messages').child;
  assert.equal(node.textContent, 'TrimLoop: Stock ' + attack);
  assert.equal(node.innerHTML, undefined);
  app.addMessage('user', '**BTN_001**');
  assert.equal(app.document.getElementById('messages').child.textContent, 'You: **BTN_001**');
});

test('number display removes padding without rounding values', () => {
  const app = loadApp();
  for (const [input, output] of [['12000.000', '12000'], ['2.50', '2.5'], ['0.000', '0'],
                                ['12.125', '12.125'], ['99999999999999.001', '99999999999999.001']]) {
    assert.equal(app.formatNumber(input), output);
  }
});
