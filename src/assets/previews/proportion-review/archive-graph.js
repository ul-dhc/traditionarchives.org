'use strict';
(() => {
  const host = document.querySelector('[data-archive-graph]');
  if (!host) return;
  async function initialize() {
    const canvas = host.querySelector('canvas'),
      ctx = canvas.getContext('2d');
    const iconBase = new URL('/assets/vendor/lucide/icons/', location.href);
    if (!ctx) return;
    const reduced = matchMedia('(prefers-reduced-motion: reduce)');
    const names = ['archive', 'audio-lines', 'mic', 'headphones', 'image', 'film', 'book-open', 'camera', 'file-text', 'map', 'scan-text'];
    const icons = await Promise.all(names.map(async name => {
      const svg = await (await fetch(new URL(name + '.svg', iconBase))).text();
      const source = svg.replace(/currentColor/g, '#c8eadf').replace(/stroke-width="2"/g, 'stroke-width="1.35"');
      const image = new Image();
      image.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(source);
      await image.decode();
      return image;
    }));
    let seed = 4127;
    const random = () => {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      return seed / 4294967296;
    };
    // Evenly distributed volumes, with local knots of material and their connections.
    const nodes = Array.from({
      length: 800
    }, (_, i) => ({
      x: (random() - .5) * 8,
      y: (random() - .5) * 8,
      z: random() * 5,
      icon: i % 6 === 0 ? Math.floor(random() * icons.length) : -1,
      tone: random()
    }));
    const edges = [];
    nodes.forEach((p, i) => {
      nodes.map((q, j) => ({
          j,
          d: (p.x - q.x) ** 2 + (p.y - q.y) ** 2 + (p.z - q.z) ** 2
        }))
        .filter(q => q.j !== i).sort((a, b) => a.d - b.d).slice(0, 5)
        .forEach(q => {
          if (q.j > i && q.d < 3.8) edges.push([i, q.j]);
        });
    });
    let w = 0,
      h = 0,
      time = 0,
      last = 0,
      frame = 0,
      paused = reduced.matches,
      visible = true;
    let aimX = 0,
      aimY = 0,
      panX = 0,
      panY = 0;
    const smooth = (a, b, x) => {
      const t = Math.max(0, Math.min(1, (x - a) / (b - a)));
      return t * t * (3 - 2 * t);
    };

    function render() {
      ctx.clearRect(0, 0, w, h);
      const wash = ctx.createRadialGradient(w * .52, h * .46, 0, w * .5, h * .5, w * .8);
      wash.addColorStop(0, '#1d4b4d');
      wash.addColorStop(.37, '#12343f');
      wash.addColorStop(1, '#071823');
      ctx.fillStyle = wash;
      ctx.fillRect(0, 0, w, h);
      const travel = time * .032;
      const yaw = Math.sin(time * .038) * .085 + panX * .025;
      const pitch = Math.cos(time * .031) * .045 + panY * .025;
      const px = nodes.map((p, i) => {
        const z = ((p.z - travel) % 5 + 5) % 5 + .6;
        const rx = p.x * Math.cos(yaw) - p.y * Math.sin(yaw);
        const ry = p.x * Math.sin(yaw) + p.y * Math.cos(yaw);
        const scale = w * .67 / z;
        const x = w * .5 + (rx + Math.sin(time * .045) * .15 + panX * .1) * scale;
        const y = h * .5 + (ry + pitch * z) * scale;
        const alpha = smooth(.6, 1.15, z) * (1 - smooth(4.4, 5.6, z));
        const front = 1 - (z - .6) / 5;
        return {
          x,
          y,
          z,
          scale,
          alpha,
          front,
          i
        };
      });
      // The full volume stays connected; wrapped distant points do not create long jumps.
      edges.forEach(([a, b]) => {
        const p = px[a],
          q = px[b];
        if (Math.abs(p.z - q.z) > 1.65 || !p.alpha || !q.alpha) return;
        if ((p.x < 0 && q.x < 0) || (p.x > w && q.x > w) || (p.y < 0 && q.y < 0) || (p.y > h && q.y > h)) return;
        const front = (p.front + q.front) * .5,
          alpha = Math.min(p.alpha, q.alpha) * (.07 + front * .22);
        ctx.strokeStyle = `rgba(136,198,193,${alpha})`;
        ctx.lineWidth = .35 + front * .55;
        ctx.beginPath();
        ctx.moveTo(p.x, p.y);
        ctx.lineTo(q.x, q.y);
        ctx.stroke();
      });
      px.sort((a, b) => b.z - a.z).forEach(p => {
        if (p.x < -45 || p.x > w + 45 || p.y < -45 || p.y > h + 45 || p.alpha < .01) return;
        const node = nodes[p.i],
          fade = p.alpha * (.34 + p.front * .66);
        if (node.icon >= 0) {
          const size = Math.max(7, Math.min(36, w * .072 / p.z));
          // A quiet pocket around each icon preserves its small linework within the graph.
          ctx.fillStyle = `rgba(11,31,40,${fade*.75})`;
          ctx.beginPath();
          ctx.arc(p.x, p.y, size * .7, 0, Math.PI * 2);
          ctx.fill();
          ctx.globalAlpha = fade;
          ctx.drawImage(icons[node.icon], p.x - size / 2, p.y - size / 2, size, size);
          ctx.globalAlpha = 1;
          ctx.strokeStyle = `rgba(148,211,197,${fade*.24})`;
          ctx.lineWidth = .55;
          ctx.beginPath();
          ctx.arc(p.x, p.y, size * .8, 0, Math.PI * 2);
          ctx.stroke();
        } else {
          const radius = .45 + p.front * 1.6;
          ctx.fillStyle = node.tone > .85 ? `rgba(221,201,158,${fade*.8})` : `rgba(166,222,204,${fade})`;
          ctx.beginPath();
          ctx.arc(p.x, p.y, radius, 0, Math.PI * 2);
          ctx.fill();
          if (p.front > .55 && node.tone > .7) {
            ctx.fillStyle = `rgba(157,225,199,${fade*.045})`;
            ctx.beginPath();
            ctx.arc(p.x, p.y, radius * 6, 0, Math.PI * 2);
            ctx.fill();
          }
        }
      });
      const veil = ctx.createRadialGradient(w * .5, h * .48, w * .15, w * .5, h * .5, w * .73);
      veil.addColorStop(0, '#06172000');
      veil.addColorStop(1, '#06172077');
      ctx.fillStyle = veil;
      ctx.fillRect(0, 0, w, h);
    }

    function tick(now) {
      frame = 0;
      if (paused || !visible || document.hidden) {
        last = 0;
        return;
      }
      const dt = last ? Math.min(now - last, 50) / 1000 : 0;
      last = now;
      time += dt;
      panX += (aimX - panX) * .022;
      panY += (aimY - panY) * .022;
      render();
      frame = requestAnimationFrame(tick);
    }

    function run() {
      cancelAnimationFrame(frame);
      frame = 0;
      last = 0;
      render();
      if (!paused && visible && !document.hidden) frame = requestAnimationFrame(tick);
    }

    function resize() {
      const rect = canvas.getBoundingClientRect();
      w = rect.width;
      h = rect.height;
      const dpr = Math.min(devicePixelRatio || 1, 2);
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      render();
    }
    canvas.addEventListener('pointermove', e => {
      if (e.pointerType !== 'mouse') return;
      const r = canvas.getBoundingClientRect();
      aimX = (e.clientX - r.left) / r.width - .5;
      aimY = (e.clientY - r.top) / r.height - .5;
    });
    canvas.addEventListener('pointerleave', () => {
      aimX = aimY = 0;
    });
    reduced.addEventListener('change', () => {
      paused = reduced.matches;
      run();
    });
    document.addEventListener('visibilitychange', run);
    new IntersectionObserver(e => {
      visible = e[0].isIntersecting;
      run();
    }).observe(canvas);
    new ResizeObserver(resize).observe(canvas);
    resize();
    run();
  }
  const loader = new IntersectionObserver(entries => {
    if (entries.some(entry => entry.isIntersecting)) {
      loader.disconnect();
      initialize().catch(() => {
        /* The decorative graph does not block the resource link. */ });
    }
  }, {
    rootMargin: '240px'
  });
  loader.observe(host);
})();
