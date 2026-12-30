'use strict';

const assert = require('node:assert/strict');
const cmp = require('../site/compare.js');

let r = cmp.toggleSelection([], { slug: 'a', name: 'A' });
assert.deepEqual(r.items.map(x => x.slug), ['a']);
assert.equal(r.limitReached, false);

r = cmp.toggleSelection(r.items, { slug: 'b', name: 'B' });
r = cmp.toggleSelection(r.items, { slug: 'c', name: 'C' });
assert.equal(r.items.length, 3);

const capped = cmp.toggleSelection(r.items, { slug: 'd', name: 'D' });
assert.equal(capped.items.length, 3);
assert.equal(capped.limitReached, true);

const removed = cmp.toggleSelection(r.items, { slug: 'b', name: 'B' });
assert.deepEqual(removed.items.map(x => x.slug), ['a', 'c']);
assert.equal(removed.limitReached, false);

assert.deepEqual(cmp.parseToolsParam('?tools=chatgpt,claude,chatgpt,bad_slug!,gemini,extra'), ['chatgpt', 'claude', 'gemini']);
assert.deepEqual(cmp.parseToolsParam(''), []);
assert.equal(cmp.formatToolsQuery(['a', 'b']), '?tools=a,b');
assert.equal(cmp.formatToolsQuery([]), '');

console.log('compare.js pure function tests passed');
