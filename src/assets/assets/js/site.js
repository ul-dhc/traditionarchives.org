'use strict';
(() => {
  // Apply the same rule to static content and links added by the map.
  const internalHosts = new Set([location.hostname, 'traditionarchives.org', 'www.traditionarchives.org', 'localhost', '127.0.0.1']);

  function externalTabs(scope) {
    const anchors = [...(scope.matches?.('a[href]') ? [scope] : []), ...scope.querySelectorAll('a[href]')];
    anchors.forEach(anchor => {
      let url;
      try {
        url = new URL(anchor.getAttribute('href'), location.href);
      } catch {
        return;
      }
      if (!['http:', 'https:'].includes(url.protocol) || internalHosts.has(url.hostname)) return;
      anchor.target = '_blank';
      anchor.relList.add('noopener', 'noreferrer');
    });
  }
  externalTabs(document);
  new MutationObserver(changes => changes.forEach(change => change.addedNodes.forEach(node => {
    if (node.nodeType === 1) externalTabs(node);
  }))).observe(document.body, {
    childList: true,
    subtree: true
  });
  const scriptUrl = document.currentScript?.src;
  // GitHub Pages cannot route a fragment on the server. Resolve shared /#LFK-style
  // addresses from the same directory data used by the archive list and map.
  if (scriptUrl && document.querySelector('.home-hero') && location.hash && !document.getElementById(location.hash.slice(1))) {
    fetch(new URL('../archives.json', scriptUrl)).then(response => response.ok ? response.json() : []).then(entries => {
      let key;
      try {
        key = decodeURIComponent(location.hash.slice(1)).toLowerCase();
      } catch {
        return;
      }
      const archive = entries.find(entry => entry.key.toLowerCase() === key || entry.id.toLowerCase() === key);
      if (archive) {
        const target = new URL('../../archives/', scriptUrl);
        target.search = location.search;
        target.hash = archive.key;
        location.replace(target.href);
      }
    }).catch(() => {
      /* The homepage stays usable if directory data is unavailable. */ });
  }
  const root = document.documentElement;
  const themeButton = document.querySelector('[data-theme-toggle]');
  const themeIcon = themeButton?.querySelector('use');
  const sizeButton = document.querySelector('[data-size-toggle]');
  const contrastPreference = window.matchMedia('(prefers-contrast: more)');
  const liveRegion = document.querySelector('[data-reading-status]');
  const menuButton = document.querySelector('[data-menu-toggle]');
  const navigation = document.querySelector('#site-navigation');
  const sizes = [1, 1.12, 1.25];
  const sizeNames = ['default', 'large', 'largest'];
  const readPreference = (key) => {
    try {
      return localStorage.getItem(key);
    } catch {
      return null;
    }
  };
  const savePreference = (key, value) => {
    try {
      localStorage.setItem(key, value);
    } catch {
      /* Private browsing may disable storage. */ }
  };
  let sizeIndex = Number(readPreference('tradition-archives-text-size')) || 0;
  if (!Number.isInteger(sizeIndex) || sizeIndex < 0 || sizeIndex >= sizes.length) sizeIndex = 0;

  const appearanceModes = ['light', 'dark', 'high-contrast'];
  const appearanceNames = {
    light: 'Light',
    dark: 'Dark',
    'high-contrast': 'High contrast'
  };

  function preferredAppearance() {
    const stored = readPreference('tradition-archives-appearance');
    if (appearanceModes.includes(stored)) return stored;
    const oldTheme = readPreference('tradition-archives-theme');
    const oldContrast = readPreference('tradition-archives-contrast');
    const mode = oldContrast === 'high' || (oldContrast === null && contrastPreference.matches) ?
      'high-contrast' : oldTheme === 'dark' ? 'dark' : 'light';
    if (oldTheme !== null || oldContrast !== null) savePreference('tradition-archives-appearance', mode);
    return mode;
  }

  function applyAppearance(mode, announce = false) {
    const high = mode === 'high-contrast';
    root.dataset.appearance = mode;
    root.dataset.theme = mode === 'light' ? 'light' : 'dark';
    root.dataset.contrast = high ? 'high' : 'standard';
    const next = appearanceModes[(appearanceModes.indexOf(mode) + 1) % appearanceModes.length];
    const description = `${appearanceNames[mode]} mode. Switch to ${appearanceNames[next].toLowerCase()} mode.`;
    themeIcon?.setAttribute('href', `#icon-${next === 'dark' ? 'moon' : next === 'high-contrast' ? 'contrast' : 'sun'}`);
    themeButton?.setAttribute('aria-label', description);
    themeButton?.setAttribute('title', description);
    themeButton?.removeAttribute('aria-pressed');
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', high ? '#000000' : mode === 'dark' ? '#222222' : '#fcfbf8');
    if (announce && liveRegion) liveRegion.textContent = `${appearanceNames[mode]} mode.`;
  }

  function applyTextSize() {
    root.style.setProperty('--text-scale', String(sizes[sizeIndex]));
    sizeButton?.setAttribute('aria-label', `${sizeIndex === sizes.length - 1 ? 'Reset' : 'Increase'} text size. Current size: ${sizeNames[sizeIndex]}.`);
    if (liveRegion) liveRegion.textContent = `Text size: ${sizeNames[sizeIndex]}.`;
  }
  applyTextSize();
  applyAppearance(preferredAppearance());
  contrastPreference.addEventListener('change', () => {
    if (!appearanceModes.includes(readPreference('tradition-archives-appearance'))) applyAppearance(preferredAppearance());
  });
  themeButton?.addEventListener('click', () => {
    const next = appearanceModes[(appearanceModes.indexOf(root.dataset.appearance) + 1) % appearanceModes.length];
    savePreference('tradition-archives-appearance', next);
    applyAppearance(next, true);
  });
  sizeButton?.addEventListener('click', () => {
    sizeIndex = (sizeIndex + 1) % sizes.length;
    applyTextSize();
    savePreference('tradition-archives-text-size', String(sizeIndex));
  });

  function closeMenu() {
    if (!navigation || !menuButton) return;
    navigation.dataset.open = 'false';
    menuButton.setAttribute('aria-expanded', 'false');
    menuButton.setAttribute('aria-label', 'Open navigation');
    menuButton.querySelector('use')?.setAttribute('href', '#icon-menu');
  }
  menuButton?.addEventListener('click', () => {
    const open = menuButton.getAttribute('aria-expanded') !== 'true';
    navigation.dataset.open = String(open);
    menuButton.setAttribute('aria-expanded', String(open));
    menuButton.setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation');
    menuButton.querySelector('use')?.setAttribute('href', open ? '#icon-x' : '#icon-menu');
  });
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && menuButton?.getAttribute('aria-expanded') === 'true') {
      closeMenu();
      menuButton.focus();
    }
  });
  navigation?.querySelectorAll('a').forEach((link) => link.addEventListener('click', closeMenu));
  window.matchMedia('(min-width: 1051px)').addEventListener('change', closeMenu);
  if (document.querySelector('.home-hero')) {
    const sectionLinks = [...document.querySelectorAll('.site-nav a[href^="#"]')];
    if ('IntersectionObserver' in window) {
      const observer = new IntersectionObserver(entries => {
        const visible = entries.filter(entry => entry.isIntersecting);
        if (!visible.length) return;
        const active = visible[visible.length - 1].target.id;
        sectionLinks.forEach(link => {
          if (link.hash === '#' + active) link.setAttribute('aria-current', 'location');
          else link.removeAttribute('aria-current');
        });
      }, {
        rootMargin: '-10% 0px -60% 0px',
        threshold: 0
      });
      sectionLinks.forEach(link => {
        const section = document.getElementById(link.hash.slice(1));
        if (section) observer.observe(section);
      });
    }
  }
})();
