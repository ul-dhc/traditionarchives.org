'use strict';
(() => {
  const directoryScriptUrl = document.currentScript.src;
  const form = document.querySelector('[data-archive-filters]');
  if (!form) return;
  const query = form.querySelector('[name=q]');
  const country = form.querySelector('[name=country]');
  const rows = [...document.querySelectorAll('[data-archive-id]')];
  const count = document.querySelector('[data-result-count]');
  const sortButtons = [...document.querySelectorAll('[data-archive-sort]')];
  const sortStatus = document.querySelector('[data-sort-status]');
  const results = document.querySelector('[data-archive-results]');
  const empty = document.querySelector('[data-empty]');
  const panel = document.querySelector('[data-map-panel]');
  const error = document.querySelector('[data-map-error]');
  const buttons = [...document.querySelectorAll('[data-view]')];
  const records = rows.map(row => row.querySelector('details'));
  const aliases = new Map();
  rows.forEach(row => {
    const record = row.querySelector('details');
    aliases.set(record.id.toLowerCase(), record);
    aliases.set(row.dataset.archiveId.toLowerCase(), record);
  });
  const icon = name => `<svg class="lucide" aria-hidden="true" focusable="false"><use href="#icon-${name}"/></svg>`;
  const normalize = value => value.normalize('NFKD').replace(/\p{Diacritic}/gu, '').toLowerCase();
  let view = 'list',
    map, markers, entries, loading, activeCalloutLayout, fitting = false,
    visible = rows;
  const params = new URLSearchParams(location.search);
  query.value = params.get('q') || '';
  country.value = params.get('country') || '';
  if (params.get('view') === 'map') view = 'map';
  let sortMode = ['az', 'za', 'country', 'country-desc'].includes(params.get('sort')) ? params.get('sort') : 'random';

  function shuffled(items) {
    const result = items.slice();
    for (let i = result.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [result[i], result[j]] = [result[j], result[i]];
    }
    return result;
  }
  let randomRows = shuffled(rows);
  const archiveName = row => row.querySelector('.archive-name').textContent.trim().replace(/^the /i, '');
  const archiveCountry = row => row.querySelector('.archive-place strong').textContent.trim();
  const compare = (a, b) => a.localeCompare(b, 'en', {
    sensitivity: 'base',
    numeric: true
  });

  function applySort() {
    let ordered = randomRows;
    if (['az', 'za'].includes(sortMode)) ordered = rows.slice().sort((a, b) => compare(archiveName(a), archiveName(b)) * (sortMode === 'za' ? -1 : 1));
    if (['country', 'country-desc'].includes(sortMode)) ordered = rows.slice().sort((a, b) => (compare(archiveCountry(a), archiveCountry(b)) || compare(archiveName(a), archiveName(b))) * (sortMode === 'country-desc' ? -1 : 1));
    results.replaceChildren(...ordered);
    sortButtons.forEach(button => {
      const countryColumn = button.dataset.archiveSort === 'country';
      const asc = countryColumn ? 'country' : 'az',
        desc = countryColumn ? 'country-desc' : 'za';
      const active = sortMode === asc || sortMode === desc;
      button.dataset.direction = active ? (sortMode === asc ? 'ascending' : 'descending') : 'none';
      button.setAttribute('aria-pressed', String(active));
      button.querySelector('use').setAttribute('href', active ? '#icon-arrow-up' : '#icon-chevrons-up-down');
      const label = countryColumn ? 'country' : 'archive';
      button.setAttribute('aria-label', active ? 'Sorted by ' + label + ', ' + (sortMode === asc ? 'A to Z. Sort Z to A' : 'Z to A. Restore random order') : 'Sort by ' + label + ', A to Z');
      button.title = button.getAttribute('aria-label');
    });
  }


  function updateUrl() {
    const url = new URL(location.href);
    ['q', 'country', 'view', 'archive', 'sort'].forEach(key => url.searchParams.delete(key));
    if (query.value.trim()) url.searchParams.set('q', query.value.trim());
    if (country.value) url.searchParams.set('country', country.value);
    if (view === 'map') url.searchParams.set('view', 'map');
    if (sortMode !== 'random') url.searchParams.set('sort', sortMode);
    history.replaceState(history.state, '', url);
  }

  function recordFor(value) {
    try {
      return aliases.get(decodeURIComponent(value || '').replace(/^#/, '').toLowerCase());
    } catch {
      return undefined;
    }
  }

  function setFragment(key) {
    const url = new URL(location.href);
    url.hash = key;
    url.searchParams.delete('archive');
    history.replaceState(null, '', url);
  }

  function showArchive(id) {
    const record = recordFor(id);
    if (!record) return;
    if (record.closest('[data-archive-id]').hidden) {
      query.value = '';
      country.value = '';
      applyFilters(false);
    }
    record.open = true;
    setFragment(record.id);
    map?.closePopup();
    record.querySelector('summary').focus({
      preventScroll: true
    });
    record.scrollIntoView({
      block: 'start',
      behavior: 'auto'
    });
  }
  records.forEach(record => record.querySelector('summary').addEventListener('click', event => {
    if (event.target.closest('[data-copy-archive]')) return;
    requestAnimationFrame(() => {
      if (record.open) setFragment(record.id);
      else if (recordFor(location.hash) === record) setFragment('');
    });
  }));
  document.addEventListener('click', event => {
    const link = event.target.closest('[data-open-archive]');
    if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    showArchive(link.dataset.openArchive);
  });
  document.querySelector('[data-expand-all]').addEventListener('click', () => visible.forEach(row => {
    row.querySelector('details').open = true;
  }));
  document.querySelector('[data-collapse-all]').addEventListener('click', () => {
    records.forEach(record => {
      record.open = false;
    });
    setFragment('');
  });
  document.querySelectorAll('[data-collapse-archive]').forEach(button => button.addEventListener('click', () => {
    const record = recordFor(button.dataset.collapseArchive);
    record.open = false;
    if (recordFor(location.hash) === record) setFragment('');
    record.querySelector('summary').focus({
      preventScroll: true
    });
    record.scrollIntoView({
      block: 'start',
      behavior: 'auto'
    });
  }));
  document.querySelectorAll('[data-copy-archive]').forEach(button => button.addEventListener('click', async event => {
    event.preventDefault();
    event.stopPropagation();
    const url = new URL(location.href);
    url.search = '';
    url.hash = button.dataset.copyArchive;
    const status = button.closest('details').querySelector('[data-copy-status]');
    const originalLabel = button.dataset.copyLabel || button.getAttribute('aria-label');
    button.dataset.copyLabel = originalLabel;
    try {
      await navigator.clipboard.writeText(url.href);
      status.textContent = 'Link copied';
      button.dataset.copyTooltip = 'Copied';
      button.dataset.copied = 'true';
      button.setAttribute('aria-label', 'Link copied');
      button.innerHTML = icon('check');
      clearTimeout(button.copyFeedbackTimer);
      button.copyFeedbackTimer = setTimeout(() => {
        button.innerHTML = icon('link');
        button.dataset.copyTooltip = 'Copy';
        delete button.dataset.copied;
        button.setAttribute('aria-label', originalLabel);
        status.textContent = '';
      }, 2000);
    } catch {
      status.textContent = `Copy this link: ${url.href}`;
    }
  }));
  window.addEventListener('hashchange', () => showArchive(location.hash));
  window.addEventListener('popstate', () => {
    const state = new URLSearchParams(location.search);
    query.value = state.get('q') || '';
    country.value = state.get('country') || '';
    const next = state.get('view') === 'map' ? 'map' : 'list';
    if (next !== view) setView(next);
    applyFilters(false, true);
    showArchive(location.hash);
  });

  function showMarkers(fit = true) {
    if (!map || !entries) return;
    markers.clearLayers();
    const ids = new Set(visible.map(row => row.dataset.archiveId));
    const cities = new Map();
    entries.filter(entry => ids.has(entry.id)).forEach(entry => {
      entry.locations.forEach(location => {
        const key = `${location.lat},${location.lng}`;
        if (!cities.has(key)) cities.set(key, {
          ...location,
          country: entry.country,
          archives: []
        });
        cities.get(key).archives.push(entry);
      });
    });
    const cityList = [...cities.values()];
    const positions = cityList.map(city => [city.lat, city.lng]);
    if (fit && positions.length) {
      fitting = true;
      map.fitBounds(positions, {
        padding: [42, 42],
        maxZoom: 7,
        animate: false
      });
      fitting = false;
    }
    // Group nearby cities in screen space as well as grouping archives in the same city.
    const groups = [];
    cityList.forEach(city => {
      const point = map.latLngToContainerPoint([city.lat, city.lng]);
      const touching = groups.filter(group => group.some(other => point.distanceTo(map.latLngToContainerPoint([other.lat, other.lng])) < 45));
      const combined = [city, ...touching.flat()];
      touching.forEach(group => groups.splice(groups.indexOf(group), 1));
      groups.push(combined);
    });
    groups.forEach(group => {
      const city = group[0];
      const archives = [...new Map(group.flatMap(item => item.archives).map(entry => [entry.id, entry])).values()];
      const position = group.reduce((sum, item) => [sum[0] + item.lat / group.length, sum[1] + item.lng / group.length], [0, 0]);
      const label = group.length > 1 ? `${archives.length} archives in ${group.length} cities. Zoom in to explore.` : `${city.city}: ${archives.length} archives`;
      const pinIcon = L.divIcon({
        className: 'archive-marker',
        html: `<span>${archives.length}</span>`,
        iconSize: [32, 32],
        iconAnchor: [16, 16]
      });
      const marker = L.marker(position, {
        icon: pinIcon,
        title: label,
        alt: label,
        keyboard: true
      }).addTo(markers);
      marker.getElement()?.setAttribute('aria-label', label);
      if (group.length > 1) {
        marker.on('click', () => map.fitBounds(group.map(item => [item.lat, item.lng]), {
          padding: [45, 45],
          maxZoom: 10,
          animate: false
        }));
        return;
      }
      const popup = document.createElement('div');
      popup.className = 'map-callout-group';
      const available = Math.max(240, map.getContainer().clientWidth - 42);
      const columns = Math.min(city.archives.length, available >= 730 ? 3 : 2);
      const width = Math.min(available, columns * 258 + (columns - 1) * 16 + 20);
      popup.style.width = `${width}px`;
      popup.style.setProperty('--callout-columns', String(columns));
      const connectors = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      connectors.classList.add('map-callout-links');
      connectors.setAttribute('aria-hidden', 'true');
      popup.append(connectors);
      const cards = [];
      city.archives.forEach(entry => {
        const item = document.createElement('article');
        item.className = 'map-archive-card';
        cards.push(item);
        const close = document.createElement('button');
        close.type = 'button';
        close.className = 'icon-button callout-close';
        close.setAttribute('aria-label', `Close ${entry.name}`);
        close.innerHTML = icon('x');
        close.addEventListener('click', () => {
          item.remove();
          if (!popup.querySelector('.map-archive-card')) map.closePopup();
          else {
            marker.getPopup().update();
            requestAnimationFrame(drawConnections);
          }
        });
        const place = document.createElement('p');
        place.className = 'callout-place';
        place.textContent = `${city.city} · ${city.country}`;
        const link = document.createElement('a');
        link.href = entry.url;
        link.dataset.openArchive = entry.id;
        link.textContent = entry.name;
        item.append(close, place, link);
        popup.append(item);
      });

      function drawConnections() {
        const rect = popup.getBoundingClientRect();
        const pin = marker.getElement().getBoundingClientRect();
        const originX = pin.left + pin.width / 2 - rect.left,
          originY = pin.top + 2 - rect.top;
        connectors.setAttribute('viewBox', `0 0 ${rect.width} ${rect.height}`);
        connectors.replaceChildren();
        const boxes = [...popup.querySelectorAll('.map-archive-card')].map(card => card.getBoundingClientRect());
        const lowest = Math.max(...boxes.map(box => box.bottom));
        boxes.forEach(box => {
          const x = box.left - rect.left + box.width / 2,
            y = box.bottom - rect.top;
          const line = document.createElementNS('http://www.w3.org/2000/svg', 'path');
          const edge = x < rect.width / 2 ? 0 : rect.width;
          line.setAttribute('d', box.bottom < lowest - 8 ? `M ${originX} ${originY} L ${edge} ${originY-10} L ${edge} ${y+8} L ${x} ${y}` : `M ${originX} ${originY} L ${x} ${y}`);
          connectors.append(line);
        });
      }
      marker.bindPopup(popup, {
        className: 'archive-callouts',
        maxWidth: width,
        minWidth: width,
        closeButton: false,
        offset: [0, -12],
        autoPanPadding: [18, 18]
      });

      function layoutCallouts() {
        const space = Math.max(220, map.getContainer().clientWidth - 42);
        const cols = Math.min(city.archives.length, space >= 730 ? 3 : 2);
        const newWidth = Math.min(space, cols * 258 + (cols - 1) * 16 + 20);
        popup.style.width = `${newWidth}px`;
        popup.style.setProperty('--callout-columns', String(cols));
        L.setOptions(marker.getPopup(), {
          minWidth: newWidth,
          maxWidth: newWidth
        });
        marker.getPopup().update();
        if (city.archives.length > 2 && map.getContainer().clientWidth < 760) {
          map.getContainer().style.minHeight = `${Math.max(350,popup.offsetHeight+80)}px`;
          map.invalidateSize({
            pan: false
          });
          marker.getPopup().update();
        }
        requestAnimationFrame(drawConnections);
      }
      marker.on('popupopen', () => {
        cards.forEach(card => {
          if (!card.isConnected) popup.append(card);
        });
        activeCalloutLayout = layoutCallouts;
        layoutCallouts();
      });
      marker.on('popupclose', () => {
        if (activeCalloutLayout === layoutCallouts) activeCalloutLayout = undefined;
        if (map.getContainer().style.minHeight) {
          map.getContainer().style.minHeight = '';
          map.invalidateSize({
            pan: false
          });
        }
      });
    });
  }
  async function showMap() {
    if (view !== 'map') return;
    if (!window.L) {
      error.hidden = false;
      return;
    }
    if (!map) {
      map = L.map('archive-map', {
        scrollWheelZoom: true,
        dragging: true,
        touchZoom: true,
        doubleClickZoom: true,
        boxZoom: true,
        keyboard: true,
        maxZoom: 19,
        zoomControl: false
      }).setView([50, 10], 3);
      L.control.zoom({
        position: 'bottomleft',
        zoomInText: icon('plus'),
        zoomOutText: icon('minus')
      }).addTo(map);
      map.attributionControl.setPrefix('<a href="https://leafletjs.com" target="_blank" rel="noopener noreferrer">Leaflet</a>');
      const tiles = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a> contributors',
        maxZoom: 19
      }).addTo(map);
      tiles.on('tileerror', () => {
        error.hidden = false;
      });
      markers = L.layerGroup().addTo(map);
      map.on('resize', () => activeCalloutLayout?.());
      map.on('zoomend', () => {
        if (!fitting) showMarkers(false);
      });
      loading = fetch(new URL('../archives.json', directoryScriptUrl)).then(response => {
        if (!response.ok) throw new Error('Directory unavailable');
        return response.json();
      }).then(data => {
        entries = data;
      }).catch(() => {
        error.hidden = false;
      });
    }
    await loading;
    if (view === 'map') {
      map.invalidateSize();
      showMarkers();
    }
  }

  function applyFilters(fit = true, preserveFragment = false) {
    const terms = normalize(query.value.trim()).split(/\s+/).filter(Boolean);
    visible = rows.filter(row => {
      const matches = (!country.value || row.dataset.country === country.value) && terms.every(term => row.dataset.search.includes(term));
      row.hidden = !matches;
      return matches;
    });
    const countries = new Set(visible.map(row => row.dataset.country)).size;
    count.textContent = `${visible.length} ${visible.length === 1 ? 'archive' : 'archives'} · ${countries} ${countries === 1 ? 'country' : 'countries'}`;
    empty.hidden = visible.length !== 0;
    const linkedRecord = recordFor(location.hash);
    if (!preserveFragment && linkedRecord?.closest('[data-archive-id]').hidden) setFragment('');
    updateUrl();
    if (view === 'map' && fit !== false) showMap();
  }

  function setView(next) {
    view = next;
    panel.hidden = view !== 'map';
    buttons.forEach(button => button.setAttribute('aria-pressed', String(button.dataset.view === view)));
    updateUrl();
    if (view === 'map') showMap();
  }
  form.addEventListener('submit', event => {
    event.preventDefault();
    applyFilters();
  });
  query.addEventListener('input', applyFilters);
  country.addEventListener('change', applyFilters);
  sortButtons.forEach(button => button.addEventListener('click', () => {
    const asc = button.dataset.archiveSort === 'country' ? 'country' : 'az';
    const desc = button.dataset.archiveSort === 'country' ? 'country-desc' : 'za';
    sortMode = sortMode === asc ? desc : sortMode === desc ? 'random' : asc;
    applySort();
    updateUrl();
    sortStatus.textContent = sortMode === 'random' ? 'Random order' : button.dataset.archiveSort + ': ' + (sortMode === asc ? 'A to Z' : 'Z to A');
  }));
  window.addEventListener('pageshow', event => {
    if (event.persisted && sortMode === 'random') {
      randomRows = shuffled(rows);
      applySort();
    }
  });

  function reset() {
    query.value = '';
    country.value = '';
    applyFilters();
    query.focus();
  }
  form.addEventListener('reset', event => {
    event.preventDefault();
    reset();
  });
  document.querySelector('[data-clear-filters]').addEventListener('click', reset);
  buttons.forEach(button => button.addEventListener('click', () => setView(button.dataset.view)));
  applySort();
  setView(view);
  applyFilters(true, true);
  if (params.get('archive')) showArchive(params.get('archive'));
  else if (location.hash) showArchive(location.hash);
})();
