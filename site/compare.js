(function (root) {
  'use strict';

  var MAX_COMPARE = 3;
  var SLUG_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;

  function toggleSelection(items, tool) {
    var list = Array.isArray(items) ? items.slice() : [];
    var idx = -1;
    for (var i = 0; i < list.length; i++) {
      if (list[i].slug === tool.slug) { idx = i; break; }
    }
    if (idx !== -1) {
      list.splice(idx, 1);
      return { items: list, limitReached: false };
    }
    if (list.length >= MAX_COMPARE) {
      return { items: list, limitReached: true };
    }
    list.push({ slug: tool.slug, name: tool.name || tool.slug });
    return { items: list, limitReached: false };
  }

  function parseToolsParam(search) {
    var raw = new URLSearchParams(search || '').get('tools') || '';
    var out = [];
    raw.split(',').forEach(function (part) {
      var s = part.trim();
      if (s && SLUG_RE.test(s) && out.indexOf(s) === -1 && out.length < MAX_COMPARE) out.push(s);
    });
    return out;
  }

  function formatToolsQuery(slugs) {
    var clean = (slugs || []).filter(function (s) { return s && SLUG_RE.test(s); }).slice(0, MAX_COMPARE);
    return clean.length ? '?tools=' + clean.join(',') : '';
  }

  function escapeHtml(value) {
    var map = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
    return String(value == null ? '' : value).replace(/[&<>"']/g, function (c) { return map[c]; });
  }

  var api = {
    MAX_COMPARE: MAX_COMPARE,
    toggleSelection: toggleSelection,
    parseToolsParam: parseToolsParam,
    formatToolsQuery: formatToolsQuery
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (typeof document === 'undefined' || !document.body) return;

  var zh = (document.body.getAttribute('data-compare-lang') || 'zh') !== 'en';
  var lang = zh ? 'zh' : 'en';
  var compareHref = document.body.getAttribute('data-compare-href') || (zh ? 'zh/compare/' : 'en/compare/');
  var storageKey = 'awesome-ai-compare-' + lang;
  var compareApp = document.getElementById('compareApp');
  var payload = null;
  if (compareApp) {
    var dataEl = document.getElementById('compare-data');
    if (dataEl) {
      try { payload = JSON.parse(dataEl.textContent).tools || {}; } catch (e) { payload = null; }
    }
  }

  var noticeTimer = null;
  var noticeText = '';
  var barEl = null;

  function t(zhText, enText) { return zh ? zhText : enText; }

  function loadStored() {
    try {
      var parsed = JSON.parse(localStorage.getItem(storageKey) || '[]');
      if (!Array.isArray(parsed)) return [];
      var out = [];
      parsed.forEach(function (item) {
        if (item && typeof item.slug === 'string' && SLUG_RE.test(item.slug) && out.length < MAX_COMPARE) {
          if (!out.some(function (x) { return x.slug === item.slug; })) {
            out.push({ slug: item.slug, name: String(item.name || item.slug).slice(0, 80) });
          }
        }
      });
      return out;
    } catch (e) { return []; }
  }

  var selected = loadStored();

  function saveStored() {
    try { localStorage.setItem(storageKey, JSON.stringify(selected)); } catch (e) {}
  }

  function isSelected(slug) {
    return selected.some(function (x) { return x.slug === slug; });
  }

  function syncButtons() {
    document.querySelectorAll('.compare-btn[data-compare-slug]').forEach(function (btn) {
      var active = isSelected(btn.getAttribute('data-compare-slug'));
      btn.classList.toggle('selected', active);
      btn.setAttribute('aria-pressed', active ? 'true' : 'false');
      btn.textContent = active ? t('✓ 已选', '✓ Added') : t('+ 对比', '+ Compare');
    });
  }

  function showNotice(text) {
    noticeText = text;
    if (noticeTimer) clearTimeout(noticeTimer);
    noticeTimer = setTimeout(function () { noticeText = ''; renderBar(); }, 2800);
  }

  function addBySlug(slug, fallbackName) {
    if (!slug) return;
    var name = fallbackName || slug;
    var btn = document.querySelector('.compare-btn[data-compare-slug="' + slug + '"]');
    if (btn && btn.getAttribute('data-compare-name')) name = btn.getAttribute('data-compare-name');
    if (payload && payload[slug]) name = payload[slug].name;
    var res = toggleSelection(selected, { slug: slug, name: name });
    if (res.limitReached) {
      showNotice(t('最多同时对比 3 个工具', 'You can compare up to 3 tools at once'));
      renderBar();
      return;
    }
    selected = res.items;
    persist(true);
  }

  function removeBySlug(slug) {
    selected = selected.filter(function (x) { return x.slug !== slug; });
    persist(true);
  }

  function persist(updateUrl) {
    saveStored();
    syncButtons();
    renderBar();
    if (compareApp && payload) {
      if (updateUrl) {
        try { window.history.replaceState(null, '', window.location.pathname + formatToolsQuery(selected.map(function (x) { return x.slug; }))); } catch (e) {}
      }
      renderCompare();
    }
  }

  function renderBar() {
    if (!barEl) {
      barEl = document.createElement('div');
      barEl.className = 'compare-bar';
      document.body.appendChild(barEl);
    }
    if (!selected.length && !noticeText) {
      barEl.hidden = true;
      return;
    }
    barEl.hidden = false;
    var chips = selected.map(function (item) {
      return '<span class="cmp-chip">' + escapeHtml(item.name) +
        '<button type="button" data-cmp-remove="' + escapeHtml(item.slug) + '" aria-label="' + t('移除 ', 'Remove ') + escapeHtml(item.name) + '">×</button></span>';
    }).join('');
    var note = noticeText ? '<span class="cmp-notice" role="status">' + escapeHtml(noticeText) + '</span>' : '';
    var hint = !noticeText && selected.length < 2 ? '<span class="cmp-hint">' + t('再选 1 个开始对比', 'Pick 1 more to compare') + '</span>' : '';
    var goHref = compareHref + formatToolsQuery(selected.map(function (x) { return x.slug; }));
    barEl.innerHTML = '<div class="compare-bar-inner"><div class="compare-bar-chips">' + chips + '</div>' + note + hint +
      '<div class="compare-bar-actions">' +
      (selected.length ? '<button type="button" class="cmp-clear" data-cmp-clear="1">' + t('清空', 'Clear') + '</button>' : '') +
      '<a class="cmp-go" href="' + escapeHtml(goHref) + '">' + t('开始对比', 'Compare') + ' (' + selected.length + '/' + MAX_COMPARE + ') →</a></div></div>';
  }

  function renderList(items, cls, emptyLabel, detailUrl) {
    if (!items || !items.length) {
      var link = detailUrl ? ' <a href="' + escapeHtml(detailUrl) + '" target="_blank" rel="noopener">' + t('查看详情页 ↗', 'View write-up ↗') + '</a>' : '';
      return '<p class="cmp-empty-note">' + escapeHtml(emptyLabel) + link + '</p>';
    }
    return '<ul class="pc-list ' + cls + '">' + items.map(function (x) { return '<li>' + escapeHtml(x) + '</li>'; }).join('') + '</ul>';
  }

  function suggestedSlugs() {
    if (!payload) return [];
    var keys = Object.keys(payload);
    var withPel = keys.filter(function (k) { return payload[k].pelicans && payload[k].pelicans.length; });
    var featured = keys.filter(function (k) { return payload[k].featured && withPel.indexOf(k) === -1; });
    var rest = keys.filter(function (k) { return withPel.indexOf(k) === -1 && featured.indexOf(k) === -1; });
    return withPel.concat(featured).concat(rest).slice(0, 10);
  }

  function renderCompare() {
    if (!compareApp || !payload) return;
    var valid = selected.map(function (x) { return x.slug; }).filter(function (s, i, arr) { return payload[s] && arr.indexOf(s) === i; }).slice(0, MAX_COMPARE);
    var tools = valid.map(function (s) { return payload[s]; });

    var picker = '<div class="cmp-picker"><span class="cmp-picker-label">' + t('快速添加工具（最多 3 个）：', 'Add tools (up to 3):') + '</span>';
    suggestedSlugs().forEach(function (slug) {
      if (!valid.includes(slug)) {
        picker += '<button type="button" class="preset-chip" data-cmp-add="' + escapeHtml(slug) + '">+ ' + escapeHtml(payload[slug].name) + '</button>';
      }
    });
    picker += '</div>';

    if (tools.length < 2) {
      compareApp.innerHTML = picker + '<div class="cmp-empty-box"><h2>' +
        (tools.length === 1 ? t('再选 1～2 个工具即可并排对比', 'Pick 1–2 more tools to compare side by side') : t('请选择 2～3 个工具开始对比', 'Choose 2–3 tools to compare')) +
        '</h2><p>' + t('可以从上方快捷添加，也可以回到目录页点击卡片底部的「+ 对比」勾选。', 'Add tools above, or go back and click “+ Compare” on tool cards.') + '</p>' +
        '<a class="primary" href="' + escapeHtml(document.body.getAttribute('data-home-href') || '../') + '">' + t('去目录挑选工具', 'Browse the directory') + '</a></div>';
      return;
    }

    function headerCell(tool) {
      return '<th scope="col"><div class="cmp-th-inner"><a class="cmp-tool-name" href="' + escapeHtml(tool.href) + '">' + escapeHtml(tool.name) + '</a>' +
        '<button type="button" class="cmp-remove-btn" data-cmp-remove="' + escapeHtml(tool.slug) + '" aria-label="' + t('移除', 'Remove') + '">×</button></div></th>';
    }

    var headHtml = '<tr><th scope="col" class="cmp-row-head">' + t('对比维度', 'Dimension') + '</th>' + tools.map(headerCell).join('') + '</tr>';
    function row(label, cellFn, cls) {
      return '<tr><th scope="row" class="cmp-row-head">' + label + '</th>' + tools.map(function (tool) {
        return '<td class="' + (cls || '') + '">' + cellFn(tool) + '</td>';
      }).join('') + '</tr>';
    }

    var rows = '';
    rows += row(t('费用', 'Pricing'), function (t0) { return '<span class="fee">' + escapeHtml(t0.fee) + '</span>'; });
    rows += row(t('分类', 'Category'), function (t0) { return escapeHtml(t0.category) + (t0.featured ? (zh ? ' · 精选' : ' · Featured') : ''); });
    rows += row(t('优点与特点', 'Strengths & features'), function (t0) {
      return renderList(t0.pros, 'pros-list', t('详情页暂未摘录优点要点', 'No pros excerpted yet'), t0.detailUrl);
    });
    rows += row(t('限制与注意', 'Limitations & notes'), function (t0) {
      return renderList(t0.cons, 'cons-list', t('详情页暂未摘录限制要点', 'No limitations excerpted yet'), t0.detailUrl);
    });
    rows += row(t('相关链接', 'Links'), function (t0) {
      return '<div class="cmp-links">' + t0.links.map(function (l) {
        return '<a href="' + escapeHtml(l.url) + '" target="_blank" rel="noopener">' + escapeHtml(l.label) + ' ↗</a>';
      }).join('') + '</div>';
    });
    rows += row(t('简介', 'Overview'), function (t0) { return '<p class="cmp-desc">' + escapeHtml(t0.desc) + '</p>'; });

    var html = picker + '<div class="cmp-table-wrap"><table class="cmp-table"><thead>' + headHtml + '</thead><tbody>' + rows + '</tbody></table></div>';

    if (tools.some(function (t0) { return t0.pelicans && t0.pelicans.length; })) {
      var pelCols = tools.map(function (t0) {
        if (!t0.pelicans || !t0.pelicans.length) {
          return '<div class="cmp-pel-col cmp-pel-missing"><p>' + t('暂无鹈鹕测试记录（该测试针对文本大模型）', 'No pelican result (test targets text LLMs)') + '</p></div>';
        }
        var sp = t0.pelicans[0];
        var metaLine = [sp.model, sp.effort, sp.postDate].filter(Boolean).join(' · ');
        var links = [];
        if (sp.postUrl) links.push('<a href="' + escapeHtml(sp.postUrl) + '" target="_blank" rel="noopener">' + t('Simon 原帖 ↗', 'Simon post ↗') + '</a>');
        if (sp.galleryUrl) links.push('<a href="' + escapeHtml(sp.galleryUrl) + '" target="_blank" rel="noopener">' + t('对比画廊 ↗', 'Gallery ↗') + '</a>');
        return '<div class="cmp-pel-col"><h3>' + escapeHtml(t0.name) + '</h3>' +
          '<div class="pel-img-wrap"><img src="' + escapeHtml(sp.image) + '" alt="' + escapeHtml(sp.alt) + '" loading="lazy"></div>' +
          '<p class="pel-model">' + escapeHtml(metaLine) + '</p>' +
          (sp.caption ? '<p class="pel-caption">' + escapeHtml(sp.caption) + '</p>' : '') +
          '<div class="pel-links">' + links.join(' · ') + '</div></div>';
      }).join('');
      html += '<section class="cmp-pel-section"><h2>' + t('鹈鹕骑自行车测试对比', 'Pelican riding a bicycle comparison') + '</h2>' +
        '<p class="pel-note">' + t('提示词：Generate an SVG of a pelican riding a bicycle。来源：Simon Willison 博客测试；趣味单题定性参考，不代表模型综合能力排名。',
          'Prompt: Generate an SVG of a pelican riding a bicycle. Source: Simon Willison. Qualitative fun test, not an overall model ranking.') + '</p>' +
        '<div class="cmp-pel-grid cols-' + tools.length + '">' + pelCols + '</div></section>';
    }

    compareApp.innerHTML = html;
  }

  document.addEventListener('click', function (e) {
    var cmpBtn = e.target.closest('.compare-btn[data-compare-slug]');
    if (cmpBtn) {
      e.preventDefault();
      e.stopPropagation();
      var slug = cmpBtn.getAttribute('data-compare-slug');
      if (isSelected(slug)) removeBySlug(slug);
      else addBySlug(slug, cmpBtn.getAttribute('data-compare-name'));
      return;
    }
    var rm = e.target.closest('[data-cmp-remove]');
    if (rm) {
      e.preventDefault();
      removeBySlug(rm.getAttribute('data-cmp-remove'));
      return;
    }
    var add = e.target.closest('[data-cmp-add]');
    if (add) {
      e.preventDefault();
      addBySlug(add.getAttribute('data-cmp-add'));
      return;
    }
    if (e.target.closest('[data-cmp-clear]')) {
      e.preventDefault();
      selected = [];
      persist(true);
    }
  }, true);

  document.addEventListener('click', function (e) {
    if (e.target.closest('a, button')) return;
    var card = e.target.closest('.card[data-tool-href]');
    if (card) window.location.href = card.getAttribute('data-tool-href');
  });

  window.addEventListener('compare:refresh', function () { syncButtons(); });
  window.addEventListener('storage', function (e) {
    if (e.key !== storageKey) return;
    selected = loadStored();
    persist(false);
  });
  window.addEventListener('popstate', function () {
    if (!compareApp || !payload) return;
    var slugs = parseToolsParam(window.location.search).filter(function (s) { return payload[s]; });
    selected = slugs.map(function (s) { return { slug: s, name: payload[s].name }; });
    saveStored();
    syncButtons();
    renderBar();
    renderCompare();
  });

  if (compareApp && payload) {
    if (window.location.search.indexOf('tools=') !== -1) {
      var slugs = parseToolsParam(window.location.search).filter(function (s) { return payload[s]; });
      selected = slugs.map(function (s) { return { slug: s, name: payload[s].name }; });
      saveStored();
    } else if (selected.length) {
      try { window.history.replaceState(null, '', window.location.pathname + formatToolsQuery(selected.map(function (x) { return x.slug; }))); } catch (e) {}
    }
  }

  syncButtons();
  renderBar();
  if (compareApp && payload) renderCompare();
})(typeof globalThis !== 'undefined' ? globalThis : this);
