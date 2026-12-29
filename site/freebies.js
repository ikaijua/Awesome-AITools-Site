(function () {
  'use strict';

  var tables = document.querySelectorAll('[data-freebies-table]');
  Array.prototype.forEach.call(tables, function (table) {
    var box = table.closest('[data-freebies-box]');
    if (!box) return;

    var search = box.querySelector('[data-freebies-search]');
    var buttons = box.querySelectorAll('[data-freebies-filter]');
    var count = box.querySelector('[data-freebies-count]');
    var empty = box.querySelector('[data-freebies-empty]');
    var rows = Array.prototype.slice.call(table.querySelectorAll('tbody tr'));
    var lang = box.getAttribute('data-lang') === 'en' ? 'en' : 'zh';
    var state = { q: '', filter: 'all' };

    function hasValue(cell) {
      if (!cell) return false;
      var text = cell.textContent.trim();
      return text !== '' && text !== '—' && text !== '–' && text !== '-';
    }

    function apply() {
      var visible = 0;
      rows.forEach(function (row) {
        var cells = row.children;
        var matchesText = !state.q || row.textContent.toLowerCase().indexOf(state.q) !== -1;
        var matchesFilter = true;
        if (state.filter === 'daily') matchesFilter = hasValue(cells[1]);
        else if (state.filter === 'monthly') matchesFilter = hasValue(cells[2]);
        else if (state.filter === 'new') matchesFilter = hasValue(cells[3]);
        var show = matchesText && matchesFilter;
        row.hidden = !show;
        if (show) visible += 1;
      });

      if (count) {
        if (lang === 'en') {
          count.textContent = (state.q || state.filter !== 'all')
            ? visible + ' of ' + rows.length + ' items'
            : rows.length + ' items';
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
        state.q = search.value.trim().toLowerCase();
        apply();
      });
    }

    Array.prototype.forEach.call(buttons, function (button) {
      button.addEventListener('click', function () {
        state.filter = button.getAttribute('data-freebies-filter') || 'all';
        Array.prototype.forEach.call(buttons, function (other) {
          var active = other === button;
          other.classList.toggle('active', active);
          other.setAttribute('aria-pressed', active ? 'true' : 'false');
        });
        apply();
      });
    });
  });
})();
