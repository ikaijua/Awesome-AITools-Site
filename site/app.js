(function (root) {
  'use strict';

  var REPO = 'https://github.com/ikaijua/Awesome-AITools';
  var PAGE_SIZE = 24;
  var FILTERS = ['all', 'free', 'mixed', 'paid', 'unknown'];
  var FEE_NAMES = {
    all: ['全部费用', 'All pricing'],
    free: ['免费', 'Free'],
    mixed: ['免费 / 付费', 'Free / Paid'],
    paid: ['付费', 'Paid'],
    unknown: ['未标明', 'Unspecified']
  };

  function esc(value) {
    var map = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
    return String(value == null ? '' : value).replace(/[&<>"']/g, function (c) { return map[c]; });
  }

  function cleanDescription(value) {
    var text = String(value || '');
    var marker = text.lastIndexOf('更多介绍');
    if (marker !== -1) {
      var tail = text.slice(marker + 4).replace(/^[ ·、,，]+|[ ·、,，]+$/g, '');
      if (tail.indexOf('。') === -1 && tail.length <= 24) {
        text = text.slice(0, marker).replace(/[ ·、,，]+$/g, '');
      }
    }
    marker = text.lastIndexOf('More Info');
    if (marker !== -1) {
      var enTail = text.slice(marker + 8).replace(/^[ ·/|]+|[ ·/|]+$/g, '');
      if (enTail.indexOf('.') === -1 && enTail.length <= 24) {
        text = text.slice(0, marker).replace(/[ ,，、·]+$/g, '');
      }
    }
    ['Detailed introduction (Chinese)', 'MusicGen Online Demo', 'MusicGen在线Demo'].forEach(function (label) {
      if (text.slice(-label.length) === label) {
        text = text.slice(0, text.length - label.length).replace(/[ ,，、·]+$/g, '');
      }
    });
    return text.trim();
  }

  function linkLabel(label, lang) {
    return String(label || '').trim().toUpperCase() === 'URL'
      ? (lang === 'zh' ? '官网' : 'Website')
      : label;
  }

  function feeType(tool) {
    var f = String(tool.fee || '').toLowerCase().replace(/免費/g, '免费');
    f = f.replace(/无免费(额度|试用)?|no free (credits?|tier|allowance)/g, '');
    var hasFree = f.indexOf('免费') !== -1 || f.indexOf('free') !== -1 || f.indexOf('试用') !== -1 || f.indexOf('trial') !== -1;
    var hasPaid = f.indexOf('paid') !== -1 || f.indexOf('付费') !== -1 || f.indexOf('收费') !== -1 || f.indexOf('$') !== -1;
    if (hasFree && hasPaid) return 'mixed';
    if (hasFree) return 'free';
    if (hasPaid) return 'paid';
    return 'unknown';
  }

  function shortFee(tool, lang) {
    var raw = String(tool.fee || '').trim();
    if (!raw) return lang === 'zh' ? '未标明' : 'Unspecified';
    if (raw.length <= 10) return raw;
    var ft = feeType(tool);
    if (ft === 'free') return lang === 'zh' ? '免费' : 'Free';
    if (ft === 'mixed') return lang === 'zh' ? '免费 / 付费' : 'Free / Paid';
    if (ft === 'paid') return lang === 'zh' ? '付费' : 'Paid';
    return lang === 'zh' ? '未标明' : 'Unspecified';
  }

  function highlight(value, terms) {
    var str = String(value == null ? '' : value);
    var lower = str.toLowerCase();
    var ranges = [];
    (terms || []).forEach(function (term) {
      var q = String(term || '').toLowerCase();
      if (!q) return;
      var pos = lower.indexOf(q);
      while (pos !== -1) {
        ranges.push([pos, pos + q.length]);
        pos = lower.indexOf(q, pos + q.length);
      }
    });
    if (!ranges.length) return esc(str);
    ranges.sort(function (a, b) { return a[0] - b[0] || b[1] - a[1]; });
    var merged = [[ranges[0][0], ranges[0][1]]];
    for (var i = 1; i < ranges.length; i++) {
      var last = merged[merged.length - 1];
      if (ranges[i][0] <= last[1]) last[1] = Math.max(last[1], ranges[i][1]);
      else merged.push([ranges[i][0], ranges[i][1]]);
    }
    var out = '', cursor = 0;
    merged.forEach(function (r) {
      out += esc(str.slice(cursor, r[0])) + '<mark>' + esc(str.slice(r[0], r[1])) + '</mark>';
      cursor = r[1];
    });
    return out + esc(str.slice(cursor));
  }

  function parseState(search) {
    var params = new URLSearchParams(search || '');
    var fee = params.get('fee') || 'all';
    return {
      q: params.get('q') || '',
      filter: FILTERS.indexOf(fee) !== -1 ? fee : 'all',
      onlyFavorites: params.get('fav') === '1'
    };
  }

  function formatState(state) {
    var params = new URLSearchParams();
    if (state.q && state.q.trim()) params.set('q', state.q.trim());
    if (state.filter && state.filter !== 'all') params.set('fee', state.filter);
    if (state.onlyFavorites) params.set('fav', '1');
    var query = params.toString();
    return query ? '?' + query : '';
  }

  var api = {
    feeType: feeType,
    cleanDescription: cleanDescription,
    linkLabel: linkLabel,
    highlight: highlight,
    parseState: parseState,
    formatState: formatState
  };

  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (typeof document === 'undefined') return;

  function $(selector) { return document.querySelector(selector); }

  var routesEl = $('#site-routes');
  if (!routesEl) return;
  var routes = JSON.parse(routesEl.textContent);
  var labelsDict = JSON.parse($('#site-labels').textContent);
  var toolPath = function (name) { return (routes.tools || {})[name]; };
  var lang = document.documentElement.lang.indexOf('en') === 0 ? 'en' : 'zh';
  var data = {};
  var initialState = parseState(window.location.search);
  var filter = initialState.filter;
  var onlyFavorites = initialState.onlyFavorites;
  var limit = PAGE_SIZE;

  var searchInput = $('#search');
  searchInput.value = initialState.q;

  var favorites = new Set();
  try { favorites = new Set(JSON.parse(localStorage.getItem('awesome-ai-favorites') || '[]')); } catch (err) {}

  function t(zh, en) { return lang === 'zh' ? zh : en; }
  function keyOf(tool) { return tool.links[0].url; }

  function applyLabels() {
    Object.keys(labelsDict).forEach(function (id) {
      var el = document.getElementById(id);
      if (el) el.innerHTML = labelsDict[id][lang === 'zh' ? 0 : 1];
    });
    searchInput.placeholder = t('搜索工具、功能或关键词…', 'Search tools, features, or keywords…');
    searchInput.setAttribute('aria-label', t('搜索工具', 'Search tools'));
    $('#clearSearch').setAttribute('aria-label', t('清除搜索', 'Clear search'));
    Object.keys(FEE_NAMES).forEach(function (name) {
      var btn = document.querySelector('[data-filter="' + name + '"]');
      if (btn) btn.textContent = FEE_NAMES[name][lang === 'zh' ? 0 : 1];
    });
    $('#favoritesOnly').textContent = t('♡ 我的收藏', '♡ Saved tools');
  }

  function renderCategories() {
    var counts = new Map();
    data[lang].forEach(function (tool) { counts.set(tool.category, (counts.get(tool.category) || 0) + 1); });
    var rows = [['', data[lang].length]].concat(Array.from(counts.entries()));
    $('#categoryList').innerHTML = rows.map(function (row) {
      var c = row[0], n = row[1];
      var href = c ? routes.categories[lang][c] : routes.homes[lang] + '#directory';
      return '<a class="category-button" href="' + esc(href) + '"><span>' + esc(c || t('全部工具', 'All tools')) + '</span><span>' + n + '</span></a>';
    }).join('');
  }

  function matchesTool(tool, terms) {
    var haystack = (tool.name + ' ' + tool.description + ' ' + tool.category).toLowerCase();
    return terms.every(function (q) { return haystack.indexOf(q) !== -1; });
  }

  function syncUrl() {
    try {
      var next = window.location.pathname + formatState({ q: searchInput.value, filter: filter, onlyFavorites: onlyFavorites }) + window.location.hash;
      if (next !== window.location.pathname + window.location.search + window.location.hash) {
        window.history.replaceState(null, '', next);
      }
    } catch (err) {}
  }

  function cardHtml(tool, idx, terms) {
    var path = toolPath(tool.name);
    var slug = path ? path.split('/').filter(Boolean).pop() : '';
    var saved = favorites.has(keyOf(tool));
    var icon = (tool.name.match(/[\p{L}\p{N}]/u) || ['✳'])[0].toUpperCase();
    var title = esc(tool.name);
    var href = path ? esc(path) : '';
    return '<article class="card tool-card"' + (href ? ' data-tool-href="' + href + '"' : '') + '>' +
      '<div class="card-top"><span class="tool-icon" aria-hidden="true">' + esc(icon) + '</span><h3>' +
      (path ? '<a class="card-link" href="' + href + '">' + highlight(tool.name, terms) + '</a>' : highlight(tool.name, terms)) +
      '</h3><button type="button" class="favorite ' + (saved ? 'selected' : '') + '" data-save="' + idx + '" aria-label="' +
      esc((saved ? t('取消收藏 ', 'Unsave ') : t('收藏 ', 'Save ')) + tool.name) + '" aria-pressed="' + saved + '">' + (saved ? '♥' : '♡') + '</button></div>' +
      '<div class="card-category">' + highlight(tool.category, terms) + (tool.featured ? t(' · 精选', ' · Featured') : '') + '</div>' +
      '<p class="card-desc">' + highlight(cleanDescription(tool.description), terms) + '</p>' +
      '<div class="card-bottom"><span class="fee" title="' + esc(tool.fee || t('未标明', 'Unspecified')) + '">' + esc(shortFee(tool, lang)) + '</span>' +
      (slug ? '<button type="button" class="compare-btn" data-compare-slug="' + esc(slug) + '" data-compare-name="' + title + '" aria-pressed="false">' + t('+ 对比', '+ Compare') + '</button>' : '') +
      '<a class="visit" href="' + esc(tool.links[0].url) + '" target="_blank" rel="noopener">' + t('访问', 'Visit') + ' ↗</a></div></article>';
  }

  function render() {
    var query = searchInput.value.trim();
    var terms = query.toLowerCase().split(/\s+/).filter(Boolean);
    var filtered = data[lang].map(function (tool, idx) { return { tool: tool, idx: idx }; }).filter(function (entry) {
      var tool = entry.tool;
      return (filter === 'all' || feeType(tool) === filter) &&
        (!onlyFavorites || favorites.has(keyOf(tool))) &&
        matchesTool(tool, terms);
    });

    $('#resultCount').textContent = t(filtered.length + ' 件工具', filtered.length + ' tools');
    var shown = filtered.slice(0, limit);
    if (shown.length) {
      $('#cards').innerHTML = shown.map(function (entry) { return cardHtml(entry.tool, entry.idx, terms); }).join('');
    } else {
      var isEmptyFavs = onlyFavorites && favorites.size === 0 && !query && filter === 'all';
      var msg = isEmptyFavs
        ? t('还没有收藏工具。点击卡片右上角的 ♡ 收藏常用工具。', 'No saved tools yet. Click ♡ on a card to save tools here.')
        : t('没有找到匹配的工具，试试其他关键词或调整筛选条件。', 'No tools match. Try another keyword or adjust the filters.');
      $('#cards').innerHTML = '<div class="empty"><p>' + msg + '</p><button type="button" class="reset-filters" data-reset-filters>' +
        t('清除搜索与筛选', 'Reset search & filters') + '</button></div>';
    }
    $('#loadMore').hidden = filtered.length <= limit;

    document.querySelectorAll('[data-filter]').forEach(function (btn) {
      var active = btn.dataset.filter === filter;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-pressed', active ? 'true' : 'false');
    });
    $('#favoritesOnly').classList.toggle('active', onlyFavorites);
    $('#favoritesOnly').setAttribute('aria-pressed', onlyFavorites ? 'true' : 'false');
    $('#clearSearch').hidden = !searchInput.value;
    syncUrl();
    window.dispatchEvent(new Event('compare:refresh'));
  }

  function saveFavorites() {
    try { localStorage.setItem('awesome-ai-favorites', JSON.stringify(Array.from(favorites))); } catch (err) {}
  }

  function toggleFavorite(toolKey) {
    if (favorites.has(toolKey)) favorites.delete(toolKey);
    else favorites.add(toolKey);
    saveFavorites();
  }

  searchInput.addEventListener('input', function () { limit = PAGE_SIZE; render(); });
  searchInput.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && searchInput.value) {
      e.stopPropagation();
      searchInput.value = '';
      limit = PAGE_SIZE;
      render();
    }
  });

  $('#clearSearch').addEventListener('click', function () {
    searchInput.value = '';
    limit = PAGE_SIZE;
    render();
    searchInput.focus();
  });

  $('#feeFilters').addEventListener('click', function (e) {
    var btn = e.target.closest('[data-filter]');
    if (!btn) return;
    filter = btn.dataset.filter;
    limit = PAGE_SIZE;
    render();
  });

  $('#favoritesOnly').addEventListener('click', function () {
    onlyFavorites = !onlyFavorites;
    limit = PAGE_SIZE;
    render();
  });

  $('#loadMore').addEventListener('click', function () {
    limit += PAGE_SIZE;
    render();
  });

  $('#cards').addEventListener('click', function (e) {
    var reset = e.target.closest('[data-reset-filters]');
    if (reset) {
      searchInput.value = '';
      filter = 'all';
      onlyFavorites = false;
      limit = PAGE_SIZE;
      render();
      searchInput.focus();
      return;
    }
    var save = e.target.closest('[data-save]');
    if (save) {
      toggleFavorite(keyOf(data[lang][Number(save.dataset.save)]));
      render();
      return;
    }

  });

  document.addEventListener('keydown', function (e) {
    if (e.key === '/' && ['INPUT', 'TEXTAREA'].indexOf(document.activeElement.tagName) === -1) {
      e.preventDefault();
      searchInput.focus();
    }
  });

  window.addEventListener('popstate', function () {
    var st = parseState(window.location.search);
    searchInput.value = st.q;
    filter = st.filter;
    onlyFavorites = st.onlyFavorites;
    limit = PAGE_SIZE;
    render();
  });

  window.addEventListener('storage', function (e) {
    if (e.key !== 'awesome-ai-favorites') return;
    try {
      favorites = new Set(JSON.parse(e.newValue || '[]'));
      render();
    } catch (err) {}
  });

  fetch(routes.data).then(function (r) {
    if (!r.ok) throw new Error('Data unavailable');
    return r.json();
  }).then(function (d) {
    data = d;
    applyLabels();
    renderCategories();
    render();
  }).catch(function () {
    $('#interactiveStatus').textContent = t(
      '交互搜索暂时无法加载；可直接点击左侧分类浏览静态目录。',
      'Interactive search is unavailable. Browse the static category pages from the sidebar instead.'
    );
  });
})(typeof globalThis !== 'undefined' ? globalThis : this);
