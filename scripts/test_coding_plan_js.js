'use strict';

const assert = require('node:assert/strict');
const cp = require('../site/coding-plan.js');

assert.equal(cp.rowMatches('Claude Pro $20 Max 5h 1×', '', 'all'), true);
assert.equal(cp.rowMatches('小米 MiMo 全档无 5h 限额', '', 'no5h'), true);
assert.equal(cp.rowMatches('MiniMax M4 不占 5h 额度', '', 'no5h'), true);
assert.equal(cp.rowMatches('Claude Ultra No 5-hour limit', '', 'no5h'), true);
assert.equal(cp.rowMatches('Claude Pro 5h 1x limit', '', 'no5h'), false);

assert.equal(cp.rowMatches('GLM-5.4 原生多模态', '', 'mm'), true);
assert.equal(cp.rowMatches('Supports vision input', '', 'mm'), true);
assert.equal(cp.rowMatches('Text-only coding model', '', 'mm'), false);

assert.equal(cp.rowMatches('Qoder Pro 首月 $9.9 特惠', '', 'promo'), true);
assert.equal(cp.rowMatches('14-day free trial included', '', 'promo'), true);
assert.equal(cp.rowMatches('Standard monthly list price $100', 'standard', 'all'), true);

assert.equal(cp.rowMatches('Claude Pro $20', 'chatgpt', 'all'), false);
assert.equal(cp.rowMatches('Claude Pro 无 5h 限额 首月特惠', 'Claude', 'promo'), true);
assert.equal(cp.rowMatches('Claude Pro 无 5h 限额', 'Claude', 'promo'), false);

console.log('coding-plan.js pure function tests passed');
