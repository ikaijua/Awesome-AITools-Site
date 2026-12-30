'use strict';

const assert = require('node:assert/strict');
const app = require('../site/app.js');

assert.equal(app.feeType({ fee: '免费' }), 'free');
assert.equal(app.feeType({ fee: 'Free' }), 'free');
assert.equal(app.feeType({ fee: '免費版本使用有文字字数限制/有付费升级版' }), 'mixed');
assert.equal(app.feeType({ fee: '付费/试用' }), 'mixed');
assert.equal(app.feeType({ fee: 'Paid/Free trial' }), 'mixed');
assert.equal(app.feeType({ fee: '付费：标准价 $0.042；无免费额度' }), 'paid');
assert.equal(app.feeType({ fee: 'Paid: $0.10; no free credits' }), 'paid');
assert.equal(app.feeType({ fee: '$0.10；有免费额度，具体限制见官方' }), 'mixed');
assert.equal(app.feeType({ fee: '' }), 'unknown');

assert.equal(app.cleanDescription('开源的 Python 库。 更多介绍 对比'), '开源的 Python 库。');
assert.equal(app.cleanDescription('Open-source library. More Info Comparison'), 'Open-source library.');
assert.equal(app.cleanDescription('Runs locally. More Info'), 'Runs locally.');

assert.equal(app.linkLabel('URL', 'zh'), '官网');
assert.equal(app.linkLabel('URL', 'en'), 'Website');
assert.equal(app.linkLabel('GitHub', 'zh'), 'GitHub');

assert.equal(
  app.highlight('ChatGPT & Claude <code>', ['chatgpt']),
  '<mark>ChatGPT</mark> &amp; Claude &lt;code&gt;'
);
assert.equal(app.highlight('DeepSeek-V3', ['deepseek', 'v3']), '<mark>DeepSeek</mark>-<mark>V3</mark>');

const parsed = app.parseState('?q=video+free&fee=free&fav=1');
assert.deepEqual(parsed, { q: 'video free', filter: 'free', onlyFavorites: true });
assert.equal(app.formatState({ q: '', filter: 'all', onlyFavorites: false }), '');
assert.equal(app.formatState({ q: 'chat', filter: 'paid', onlyFavorites: false }), '?q=chat&fee=paid');

console.log('app.js pure function tests passed');
