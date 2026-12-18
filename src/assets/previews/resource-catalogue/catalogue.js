'use strict';
// Static adaptation of digitalhumanities.lv's ResourceDirectory card/filter/detailPanel pattern.
(() => {
  const root = document.querySelector('[data-visual-directory]');
  if (!root) return;
  const cards = [...root.querySelectorAll('[data-card]')],
    search = root.querySelector('[data-resource-search]');
  const sort = root.querySelector('[data-resource-sort]'),
    list = root.querySelector('[data-resource-list]');
  const filters = root.querySelector('.catalogue-filters'),
    count = root.querySelector('[data-resource-count]');
  const country = [...root.querySelectorAll('[data-country]')],
    types = [...root.querySelectorAll('[data-type]')];
  const activeFilters = root.querySelector('[data-active-filters]');
  const detailPanel = root.querySelector('[data-resource-panel]'),
    content = root.querySelector('[data-resource-panel-content]');
  const normalize = value => value.normalize('NFKD').replace(/\p{Diacritic}/gu, '').toLowerCase();
  let opener = null,
    activeCard = null;

  function shuffle(items) {
    const result = [...items];
    for (let i = result.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [result[i], result[j]] = [result[j], result[i]];
    }
    return result;
  }
  let randomOrder = shuffle(cards);
  const defaultSort = sort.value;
  const noun = root.dataset.collection === 'datasets' ? 'dataset' : 'resource';
  if (matchMedia('(max-width:1050px)').matches) filters.open = false;

  function renderActiveFilters() {
    if (!activeFilters) return;
    const selected = [];
    if (search.value.trim()) selected.push({
      kind: 'search',
      label: 'Search: ' + search.value.trim(),
      description: 'search filter',
      clear: () => {
        search.value = '';
      }
    });
    country.filter(input => input.checked).forEach(input => selected.push({
      kind: 'country',
      label: input.value,
      description: 'country filter: ' + input.value,
      clear: () => {
        input.checked = false;
      }
    }));
    const typeLabel = root.dataset.collection === 'datasets' ? 'genre' : 'resource type';
    types.filter(input => input.checked).forEach(input => selected.push({
      kind: typeLabel === 'genre' ? 'genre' : 'type',
      label: input.value,
      description: typeLabel + ' filter: ' + input.value,
      clear: () => {
        input.checked = false;
      }
    }));
    const buttons = selected.map((item, index) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'catalogue-filter-tag';
      button.dataset.filterKind = item.kind;
      button.setAttribute('aria-label', 'Remove ' + item.description);
      button.title = 'Remove filter';
      const label = document.createElement('span');
      label.textContent = item.label;
      const icon = root.querySelector('[data-resource-clear] svg').cloneNode(true);
      button.append(label, icon);
      button.addEventListener('click', () => {
        item.clear();
        apply();
        const remaining = [...activeFilters.querySelectorAll('button')];
        (remaining[Math.min(index, remaining.length - 1)] || search).focus({
          preventScroll: true
        });
      });
      return button;
    });
    activeFilters.replaceChildren(...buttons);
    activeFilters.hidden = buttons.length === 0;
  }

  function apply() {
    const terms = normalize(search.value.trim()).split(/\s+/).filter(Boolean);
    const chosenCountry = country.filter(x => x.checked).map(x => x.value),
      chosenTypes = types.filter(x => x.checked).map(x => x.value);
    const active = terms.length || chosenCountry.length || chosenTypes.length;
    const ordered = sort.value === 'random' ? randomOrder : [...cards].sort((a, b) => a.querySelector('h2,h3').textContent.localeCompare(b.querySelector('h2,h3').textContent, 'en') * (sort.value === 'za' ? -1 : 1));
    let total = 0,
      shown = 0;
    ordered.forEach(card => {
      const countries = JSON.parse(card.dataset.countries),
        categories = JSON.parse(card.dataset.types);
      const match = terms.every(term => normalize(card.dataset.search).includes(term)) && (!chosenCountry.length || chosenCountry.some(v => countries.includes(v))) && (!chosenTypes.length || chosenTypes.some(v => categories.includes(v)));
      if (match) total++;
      const display = match && (root.dataset.mode !== 'home' || active || shown < 6);
      card.hidden = !display;
      if (display) shown++;
      list.append(card);
    });
    count.textContent = shown < total ? `${shown} of ${total} ${noun}s` : `${total} ${noun}${total===1?'':'s'}`;
    root.querySelector('[data-no-results]').hidden = total !== 0;
    renderActiveFilters();
    if (activeCard) {
      if (activeCard.hidden) close(false);
      else placeDetail();
    }
  }

  function placeDetail() {
    if (!activeCard) return;
    const visible = cards.filter(card => !card.hidden).sort((a, b) => a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1);
    const columns = list.dataset.view === 'list' ? 1 : Math.max(1, getComputedStyle(list).gridTemplateColumns.split(' ').length);
    const index = visible.indexOf(activeCard),
      last = Math.min(visible.length - 1, Math.floor(index / columns) * columns + columns - 1);
    if (visible[last].nextElementSibling !== detailPanel) visible[last].after(detailPanel);
  }

  function close(restoreFocus = true) {
    if (!activeCard) return;
    opener?.setAttribute('aria-expanded', 'false');
    activeCard.classList.remove('is-expanded');
    detailPanel.hidden = true;
    activeCard = null;
    history.replaceState(null, '', location.pathname + location.search);
    if (restoreFocus) {
      opener?.focus({
        preventScroll: true
      });
      opener?.scrollIntoView({
        block: 'nearest'
      });
    }
  }

  function open(card, updateHash = true) {
    if (activeCard === card) {
      close();
      return;
    }
    if (activeCard) {
      opener?.setAttribute('aria-expanded', 'false');
      activeCard.classList.remove('is-expanded');
    }
    activeCard = card;
    content.replaceChildren(card.querySelector('[data-resource-detail]').content.cloneNode(true));
    opener = card.querySelector('[data-open-resource-detail]');
    opener.setAttribute('aria-expanded', 'true');
    card.classList.add('is-expanded');
    detailPanel.hidden = false;
    placeDetail();
    if (updateHash) history.replaceState(null, '', '#' + encodeURIComponent(card.dataset.slug));
    requestAnimationFrame(() => {
      if (activeCard !== card) return;
      const heading = content.querySelector('#resource-detail-title');
      heading.setAttribute('tabindex', '-1');
      heading.focus({
        preventScroll: true
      });
      detailPanel.scrollIntoView({
        block: 'start',
        behavior: 'instant'
      });
    });
  }
  cards.forEach(card => card.querySelector('[data-open-resource-detail]').addEventListener('click', event => {
    event.preventDefault();
    open(card);
  }));
  root.querySelector('[data-collapse-resource-detail]').addEventListener('click', () => close());
  root.addEventListener('keydown', event => {
    if (event.key === 'Escape' && activeCard) {
      event.preventDefault();
      close();
    }
  });
  new ResizeObserver(() => {
    if (activeCard) placeDetail();
  }).observe(list);
  root.querySelector('[data-copy-resource-link]').addEventListener('click', async event => {
    const button = event.currentTarget,
      label = button.querySelector('span'),
      symbol = button.querySelector('use');
    const feedback = text => {
      label.textContent = text;
      button.title = text;
      button.setAttribute('aria-label', text);
    };
    try {
      await navigator.clipboard.writeText(location.href);
      feedback('Copied');
      symbol.setAttribute('href', '#icon-check');
      button.classList.add('is-copied');
      setTimeout(() => {
        feedback('Copy');
        symbol.setAttribute('href', '#icon-link');
        button.classList.remove('is-copied');
        button.setAttribute('aria-label', 'Copy link');
      }, 2000);
    } catch {
      feedback('Copy the address from your browser');
    }
  });
  root.querySelectorAll('[data-resource-view]').forEach(button => button.addEventListener('click', () => {
    list.dataset.view = button.dataset.resourceView;
    if (activeCard) placeDetail();
    root.querySelectorAll('[data-resource-view]').forEach(b => b.setAttribute('aria-pressed', String(b === button)));
  }));
  search.addEventListener('input', apply);
  sort.addEventListener('change', apply);
  [...country, ...types].forEach(input => input.addEventListener('change', apply));
  root.querySelector('[data-resource-clear]').addEventListener('click', () => {
    search.value = '';
    [...country, ...types].forEach(x => x.checked = false);
    apply();
  });

  function hash() {
    let id;
    try {
      id = decodeURIComponent(location.hash.slice(1));
    } catch {
      return;
    }
    const card = cards.find(x => x.dataset.slug === id);
    if (card && activeCard !== card) {
      open(card, false);
    } else if (!id && activeCard) close(false);
  }
  addEventListener('pageshow', event => {
    if (event.persisted) {
      randomOrder = shuffle(cards);
      sort.value = defaultSort;
      apply();
    }
  });

  function refreshFilterScroll() {
    root.querySelectorAll('.filter-options').forEach(box => {
      const overflow = box.clientHeight > 0 && box.scrollHeight > box.clientHeight + 2;
      const hint = box.parentElement.querySelector('.filter-scroll-hint');
      box.classList.toggle('is-scrollable', overflow);
      hint.hidden = !overflow;
      if (overflow) {
        const end = box.scrollTop + box.clientHeight >= box.scrollHeight - 4;
        hint.classList.toggle('at-end', end);
        hint.querySelector('span').textContent = end ? 'More options above' : 'Scroll for more';
      }
    });
  }
  root.querySelectorAll('.filter-options').forEach(box => box.addEventListener('scroll', refreshFilterScroll, {
    passive: true
  }));
  filters.addEventListener('toggle', refreshFilterScroll);
  const filterResize = new ResizeObserver(refreshFilterScroll);
  root.querySelectorAll('.filter-options').forEach(box => filterResize.observe(box));
  requestAnimationFrame(refreshFilterScroll);
  addEventListener('hashchange', hash);
  apply();
  hash();
})();
