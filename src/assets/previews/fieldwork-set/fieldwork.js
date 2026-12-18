(() => {
  'use strict';
  const root = document.querySelector('[data-fieldwork-set]');
  if (!root) return;
  const records = JSON.parse(document.getElementById('fieldwork-data').textContent);
  const groups = [];
  for (let a = 0; a < records.length; a++)
    for (let b = a + 1; b < records.length; b++)
      for (let c = b + 1; c < records.length; c++) {
        const trio = [records[a], records[b], records[c]];
        if (['archive_group', 'archive_country'].every(key => new Set(trio.map(r => r[key])).size === 3)) groups.push(trio);
      }
  const signature = group => group.map(r => r.id).sort().join('|');
  let previous = '';
  try {
    previous = localStorage.getItem('tradition-archives-photo-set') || '';
  } catch {}
  const eligible = groups.filter(g => signature(g) !== previous);
  const options = eligible.length ? eligible : groups;
  if (!options.length) return;
  // Balance countries first, then archives; photo-rich collections get no extra weight.
  const countryBuckets = new Map();
  options.forEach(group => {
    const key = group.map(r => r.archive_country).sort().join('|');
    if (!countryBuckets.has(key)) countryBuckets.set(key, []);
    countryBuckets.get(key).push(group);
  });
  const pick = items => items[Math.floor(Math.random() * items.length)];
  const countryOptions = pick([...countryBuckets.values()]);
  const archiveBuckets = new Map();
  countryOptions.forEach(group => {
    const key = group.map(r => r.archive_group).sort().join('|');
    if (!archiveBuckets.has(key)) archiveBuckets.set(key, []);
    archiveBuckets.get(key).push(group);
  });
  const selected = pick(pick([...archiveBuckets.values()])).slice();
  for (let i = selected.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [selected[i], selected[j]] = [selected[j], selected[i]];
  }
  try {
    localStorage.setItem('tradition-archives-photo-set', signature(selected));
  } catch {}
  const track = root.querySelector('.fieldwork-track');
  const icon = () => {
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('aria-hidden', 'true');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('class', 'lucide');
    const use = document.createElementNS('http://www.w3.org/2000/svg', 'use');
    use.setAttribute('href', '#icon-arrow-up-right');
    svg.append(use);
    return svg;
  };
  selected.forEach((r, index) => {
    const figure = document.createElement('figure');
    figure.className = 'fieldwork-photo';
    figure.dataset.photoId = r.id;
    figure.dataset.archive = r.archive_group;
    figure.dataset.country = r.archive_country;
    figure.dataset.sceneCountry = r.country_of_scene;
    const media = document.createElement('div');
    media.className = 'fieldwork-image';
    const image = document.createElement('img');
    image.referrerPolicy = 'no-referrer';
    image.src = r.preview_url;
    image.alt = r.title;
    image.width = r.width;
    image.height = r.height;
    image.loading = index ? 'lazy' : 'eager';
    if (!index) image.fetchPriority = 'high';
    media.append(image);
    const caption = document.createElement('figcaption');
    const text = document.createElement('p');
    text.textContent = r.caption_short || r.caption_en;
    const source = document.createElement('a');
    source.href = r.item_url;
    source.target = '_blank';
    source.rel = 'noopener noreferrer';
    source.title = r.archive + ' · ' + r.archive_reference;
    source.setAttribute('aria-label', r.archive + ' · ' + r.archive_country + ' · ' + r.archive_reference);
    source.append(document.createTextNode((r.source_label || r.archive_group) + ' · ' + r.archive_country), icon());
    text.append(document.createTextNode(' '), source);
    caption.append(text);
    figure.append(media, caption);
    track.append(figure);
  });
  const previousButton = root.querySelector('[data-photo-previous]'),
    nextButton = root.querySelector('[data-photo-next]'),
    position = root.querySelector('output');
  let current = 0;

  function update() {
    current = Math.max(0, Math.min(2, Math.round(track.scrollLeft / (track.clientWidth + 16))));
    position.value = (current + 1) + ' / 3';
    previousButton.disabled = current === 0;
    nextButton.disabled = current === 2;
  }

  function move(step) {
    track.scrollTo({
      left: Math.max(0, Math.min(2, current + step)) * (track.clientWidth + 16),
      behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth'
    });
  }
  previousButton.addEventListener('click', () => move(-1));
  nextButton.addEventListener('click', () => move(1));
  track.addEventListener('scroll', update, {
    passive: true
  });
  window.addEventListener('resize', update);
  track.addEventListener('keydown', e => {
    if (['ArrowLeft', 'ArrowRight'].includes(e.key)) {
      e.preventDefault();
      move(e.key === 'ArrowRight' ? 1 : -1);
    }
  });
  update();
})();
