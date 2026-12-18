'use strict';
(() => {
  const design = new URLSearchParams(location.search).get('design');
  document.body.dataset.direction = design === 'b' ? 'b' : 'a';
  if (!document.querySelector('main.landing,main.collection-page')) return;
  const newsTools = document.querySelector('[data-news-tools]');
  const newsRows = [...document.querySelectorAll('.event-record[data-news-categories]')];
  let activeNewsCategory = 'all';

  function filterNews(category) {
    activeNewsCategory = category;
    let count = 0;
    newsRows.forEach(row => {
      row.hidden = category !== 'all' && !row.dataset.newsCategories.split('|').includes(category);
      if (!row.hidden) count++;
    });
    newsTools.querySelectorAll('[data-news-filter]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.newsFilter === category)));
    newsTools.querySelector('[data-news-filter-count]').textContent = `${count} ${count === 1 ? 'entry' : 'entries'}`;
  }
  if (newsTools) {
    newsTools.hidden = false;
    newsTools.querySelectorAll('[data-news-filter]').forEach(button => {
      button.addEventListener('click', () => filterNews(activeNewsCategory === button.dataset.newsFilter ? 'all' : button.dataset.newsFilter));
    });
  }

  function revealHash() {
    let id;
    try {
      id = decodeURIComponent(location.hash.slice(1));
    } catch {
      return;
    }
    const target = id && document.getElementById(id);
    if (!target || target.matches('[data-card]')) return;
    if (newsTools && target.closest('.event-record')?.hidden) filterNews('all');
    let disclosure = target.closest('details');
    while (disclosure) {
      disclosure.open = true;
      disclosure = disclosure.parentElement?.closest('details');
    }
    requestAnimationFrame(() => target.scrollIntoView({
      block: 'start',
      behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'
    }));
  }
  window.addEventListener('hashchange', revealHash);
  document.addEventListener('click', event => {
    if (event.defaultPrevented) return;
    const anchor = event.target.closest('a[href]');
    if (!anchor) return;
    const url = new URL(anchor.href, location.href);
    if (url.origin === location.origin && url.pathname === location.pathname && url.hash === location.hash) {
      requestAnimationFrame(revealHash);
    }
  });
  if (location.hash) revealHash();
  document.querySelectorAll('[data-news-link]').forEach(button => {
    button.addEventListener('click', async event => {
      event.preventDefault();
      event.stopPropagation();
      const address = new URL(button.dataset.newsLink, location.href).href;
      const status = document.querySelector('[data-news-copy-status]');
      try {
        await navigator.clipboard.writeText(address);
        button.dataset.copied = 'true';
        button.dataset.copyTooltip = 'Copied';
        button.querySelector('use')?.setAttribute('href', '#icon-check');
        button.setAttribute('aria-label', 'Link copied');
        if (status) status.textContent = 'News link copied';
        clearTimeout(button.copyFeedbackTimer);
        button.copyFeedbackTimer = setTimeout(() => {
          delete button.dataset.copied;
          button.dataset.copyTooltip = 'Copy';
          button.querySelector('use')?.setAttribute('href', '#icon-link');
          button.setAttribute('aria-label', 'Copy link to this news item');
          if (status) status.textContent = '';
        }, 2000);
      } catch {
        if (status) status.textContent = 'Could not copy the link. Please copy the news address from your browser.';
      }
    });
  });
  const resources = document.querySelector('[data-resource-directory]');
  if (resources) {
    const form = resources.querySelector('form'),
      query = resources.querySelector('#resource-query');
    const country = resources.querySelector('#resource-country'),
      type = resources.querySelector('#resource-type');
    const rows = [...resources.querySelectorAll('[data-resource-record]')];
    const normalize = value => value.normalize('NFKD').replace(/\p{Diacritic}/gu, '').toLowerCase();

    function filter() {
      const terms = normalize(query.value.trim()).split(/\s+/).filter(Boolean);
      let total = 0;
      rows.forEach(row => {
        const shown = (!country.value || row.dataset.country.split(',').map(s => s.trim()).includes(country.value.toLowerCase())) && (!type.value || row.dataset.type.split(',').map(s => s.trim()).includes(type.value.toLowerCase())) && terms.every(term => normalize(row.dataset.search).includes(term));
        row.hidden = !shown;
        if (shown) total++;
      });
      resources.querySelector('[data-resource-count]').textContent = total ? `${total} ${total===1?'resource':'resources'}` : 'No resources found. Try another search or clear the filters.';
    }
    form.addEventListener('submit', event => event.preventDefault());
    query.addEventListener('input', filter);
    country.addEventListener('change', filter);
    type.addEventListener('change', filter);
    form.addEventListener('reset', () => requestAnimationFrame(filter));
  }
})();
