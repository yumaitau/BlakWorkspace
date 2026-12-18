'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const { anchors, inspect, apply } = require('./patch.cjs');

function bundle() {
  return anchors.map(([, before]) => before).join('\n');
}

test('a moved anchor is named and a matching bundle asks for the new hash', () => {
  const source = bundle().replace(anchors[0][1], 'gone');
  const missing = inspect(source);
  assert.deepEqual(missing.missing, ['accounts']);
  const intact = bundle();
  const report = inspect(intact);
  assert.deepEqual(report.missing, []);
  assert.equal(report.pinned, false);
  assert.match(report.hash, /^[a-f0-9]{64}$/);
  assert.throws(() => apply(intact), /Anchors still match/);
});

test('the pinned hash applies every hook once', () => {
  const source = bundle();
  const pin = createHash('sha256').update(source).digest('hex');
  const patched = apply(source, pin);
  assert.match(patched, /role-bridge\.cjs/);
  assert.equal(patched.split('registerRoutes').length, 2);
  assert.equal(patched.split('validateExternal').length, 2);
});

test('integration updates reject a MongoDB operator as integrationId (CVE-2026-155369)', async () => {
  const source = bundle();
  const pin = createHash('sha256').update(source).digest('hex');
  const patched = apply(source, pin);
  class MeteorError extends Error {}
  const Meteor = { Error: MeteorError };
  for (const [name, anchor] of anchors.filter(([key]) => key.endsWith('Integration'))) {
    const start = patched.indexOf(anchor);
    const guard = patched.slice(start, patched.indexOf('});', start) + 3);
    const update = new Function('Meteor', `${guard}\n return 'reached'; };\n return ${anchor.match(/const (\w+)/)[1]};`)(Meteor);
    await assert.rejects(update('u1', { $ne: null }, {}), MeteorError, name);
    await assert.rejects(update('u1', '', {}), MeteorError, name);
    assert.equal(await update('u1', 'abc', {}), 'reached', name);
  }
});
