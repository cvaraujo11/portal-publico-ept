const { test } = require('node:test');
const assert = require('node:assert/strict');
const { vazio, validar, mesclar } = require('../publico/caderno.js');

test('mescla favoritos e notas sem substituir anotações locais', () => {
  const local = vazio();
  local.artigos[28] = { favorito: false, nota: 'local' };
  const entrada = vazio();
  entrada.artigos[28] = { favorito: true, nota: 'outra' };
  entrada.artigos[75] = { favorito: false, nota: '<b>texto</b>' };
  assert.deepEqual(mesclar(local, entrada), ['28']);
  assert.deepEqual(local.artigos[28], { favorito: true, nota: 'local' });
  assert.deepEqual(local.artigos[75], entrada.artigos[75]);
  assert.deepEqual(validar(JSON.parse(JSON.stringify(local))), local);
});

test('rejeita a importação inteira antes de alterar o caderno', () => {
  const local = vazio();
  local.artigos[1] = { favorito: true, nota: 'minha nota' };
  const original = JSON.stringify(local);
  const item = { favorito: true, nota: '' };
  for (const entrada of [
    null, {}, { ...vazio(), norma: 'outra' }, { ...vazio(), versao: 2 },
    { ...vazio(), artigos: [] }, { ...vazio(), artigos: null },
    ...[{ 76: item }, { 0: item }, { '01': item }, { 3: null },
      { 3: { favorito: 1, nota: '' } }, { 3: { ...item, nota: 'x'.repeat(1001) } },
      { 3: { ...item, nota: [] } }, { 3: { ...item, extra: true } },
    ].map(invalidos => ({ ...vazio(), artigos: { 2: item, ...invalidos } })),
  ]) {
    assert.throws(() => mesclar(local, entrada));
    assert.equal(JSON.stringify(local), original);
  }
});
