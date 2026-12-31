(function (root) {
  'use strict';

  var FILTER_KEYWORDS = {
    no5h: ['无 5h', '免 5h', '不占 5h', '无 5 小时', 'no 5h', 'no 5-hour', 'without a 5-hour'],
    mm: ['多模态', '视觉', '图像理解', 'vision', 'multimodal'],
    promo: ['首月', '首两月', '特惠', '试用', '免费档', '¥9.9', '$9.9', 'promo', 'trial', 'first month', 'first two months', 'free tier', '$0']
  };

  function rowMatches(rowText, query, filter) {
    var text = String(rowText || '').toLowerCase();
    var q = String(query || '').trim().toLowerCase();
    if (q && text.indexOf(q) === -1) return false;
    if (!filter || filter === 'all') return true;
    var kws = FILTER_KEYWORDS[filter] || [];
    for (var i = 0; i < kws.length; i++) {
      if (text.indexOf(kws[i]) !== -1) return true;
    }
    return false;
  }

  var api = { rowMatches: rowMatches, filterKeywords: FILTER_KEYWORDS };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (typeof document === 'undefined') return;

  var tables = document.querySelectorAll('[data-cp-table]');
  Array.prototype.forEach.call(tables, function (table) {
    var box = table.closest('[data-cp-box]');
    if (!box) return;

    var search = box.querySelector('[data-cp-search]');
    var buttons = box.querySelectorAll('[data-cp-filter]');
    var count = box.querySelector('[data-cp-count]');
    var empty = box.querySelector('[data-cp-empty]');
    var rows = Array.prototype.slice.call(table.querySelectorAll('tbody tr'));
    var lang = box.getAttribute('data-lang') === 'en' ? 'en' : 'zh';
    var state = { q: '', filter: 'all' };

    function apply() {
      var visible = 0;
      rows.forEach(function (row) {
        var show = rowMatches(row.textContent || '', state.q, state.filter);
        row.hidden = !show;
        if (show) visible += 1;
      });
      if (count) {
        if (lang === 'en') {
          count.textContent = (state.q || state.filter !== 'all')
            ? visible + ' of ' + rows.length + ' plans'
            : rows.length + ' plans';
        } else {
          count.textContent = (state.q || state.filter !== 'all')
            ? '匹配 ' + visible + ' / 共 ' + rows.length + ' 项'
            : '共 ' + rows.length + ' 项';
        }
      }
      if (empty) empty.hidden = visible !== 0;
    }

    if (search) {
      search.addEventListener('input', function () {
        state.q = search.value;
        apply();
      });
    }

    Array.prototype.forEach.call(buttons, function (button) {
      button.addEventListener('click', function () {
        state.filter = button.getAttribute('data-cp-filter') || 'all';
        Array.prototype.forEach.call(buttons, function (other) {
          var active = other === button;
          other.classList.toggle('active', active);
          other.setAttribute('aria-pressed', active ? 'true' : 'false');
        });
        apply();
      });
    });
  });
})(typeof globalThis !== 'undefined' ? globalThis : this);
