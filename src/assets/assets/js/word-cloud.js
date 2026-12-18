'use strict';
(() => {
  const host = document.querySelector('[data-word-cloud]');
  if (!host) return;
  const canvas = host.querySelector('canvas'),
    ctx = canvas.getContext('2d');
  if (!ctx) return;
  const button = host.querySelector('[data-cloud-toggle]');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const words = [
    'folklore', 'béaloideas', 'rahvaluule', 'folklora', 'folkeminne',
    'kansanperinne', 'folkminnen', 'oral history', 'atmiņa', 'stāsti',
    'mémoire', 'récits', 'narratives', 'archives', 'dziesmas',
    'laulud', 'Erinnerung', 'Erzählung', 'tradiciones', 'memoria',
    'sagor', 'perinne', 'tradition', 'voices'
  ];
  // An artistic multilingual word field, not a measured semantic network.
  const points = words.map((word, i) => {
    const y = 1 - 2 * (i + .5) / words.length;
    const angle = i * Math.PI * (3 - Math.sqrt(5));
    const radius = Math.sqrt(1 - y * y);
    return {
      word,
      x: Math.cos(angle) * radius,
      y,
      z: Math.sin(angle) * radius,
      i
    };
  });
  const edges = [];
  points.forEach((p, i) => {
    points.map((q, j) => ({
        j,
        d: (p.x - q.x) ** 2 + (p.y - q.y) ** 2 + (p.z - q.z) ** 2
      }))
      .filter(q => q.j !== i).sort((a, b) => a.d - b.d).slice(0, 3)
      .forEach(q => {
        if (!edges.some(e => e[0] === q.j && e[1] === i)) edges.push([i, q.j]);
      });
  });
  let width = 0,
    height = 0,
    phase = .38,
    last = 0,
    frame = 0,
    visible = false;
  let paused = reduced.matches,
    pointerX = 0,
    pointerY = 0,
    tiltX = 0,
    tiltY = 0;

  function syncButton() {
    button.textContent = paused ? 'Play motion' : 'Pause motion';
  }

  function project(p) {
    const angle = phase + tiltX * .13;
    const x = p.x * Math.cos(angle) + p.z * Math.sin(angle);
    const z = -p.x * Math.sin(angle) + p.z * Math.cos(angle);
    const pitch = .12 + tiltY * .1;
    const y = p.y * Math.cos(pitch) - z * Math.sin(pitch);
    const depth = p.y * Math.sin(pitch) + z * Math.cos(pitch);
    const perspective = 2.8 / (2.8 - depth * .5);
    return {
      x: width * .5 + x * width * .405 * perspective,
      y: height * .46 + y * height * .34 * perspective,
      depth,
      perspective,
      i: p.i,
      word: p.word
    };
  }

  function draw() {
    ctx.clearRect(0, 0, width, height);
    const wash = ctx.createRadialGradient(width * .43, height * .48, 0, width * .5, height * .5, width * .65);
    wash.addColorStop(0, '#1c514f');
    wash.addColorStop(.6, '#123b3e');
    wash.addColorStop(1, '#0c252f');
    ctx.fillStyle = wash;
    ctx.fillRect(0, 0, width, height);
    // Quiet particles provide depth behind the type.
    for (let i = 0; i < 64; i++) {
      const x = ((i * .61803398875 + phase * .002) % 1) * width;
      const y = ((i * .38196601125) % 1) * height;
      ctx.fillStyle = `rgba(177,223,210,${.04+(i%5)*.018})`;
      ctx.beginPath();
      ctx.arc(x, y, i % 7 === 0 ? 1.1 : .6, 0, Math.PI * 2);
      ctx.fill();
    }
    const projected = points.map(project);
    edges.forEach(([a, b]) => {
      const p = projected[a],
        q = projected[b];
      ctx.strokeStyle = `rgba(158,220,207,${.075+(p.depth+q.depth+2)*.027})`;
      ctx.lineWidth = .6;
      ctx.beginPath();
      ctx.moveTo(p.x, p.y);
      ctx.lineTo(q.x, q.y);
      ctx.stroke();
    });
    const occupied = [];
    // Foreground words get priority; distant words remain an atmospheric layer.
    projected.sort((a, b) => b.depth - a.depth).forEach(p => {
      const front = (p.depth + 1) / 2;
      const size = (width < 420 ? 12 : 14) + front * (width < 420 ? 9 : 15);
      ctx.font = `${p.i%4===0?'italic ':''}${p.i%3===0?'500':'400'} ${size.toFixed(1)}px ${p.i%3===0?'Arial, sans-serif':'Georgia, serif'}`;
      const textWidth = ctx.measureText(p.word).width;
      const x = Math.max(textWidth / 2 + 12, Math.min(width - textWidth / 2 - 12, p.x));
      const y = Math.max(size, Math.min(height - 35, p.y));
      const bounds = {
        x: x - textWidth / 2 - 5,
        y: y - size * .75,
        w: textWidth + 10,
        h: size + 4
      };
      const overlap = occupied.some(r => bounds.x < r.x + r.w && bounds.x + bounds.w > r.x && bounds.y < r.y + r.h && bounds.y + bounds.h > r.y);
      // Every graph point remains, while overlapping word labels fade into the cloud.
      ctx.fillStyle = `rgba(157,219,202,${.25+front*.5})`;
      ctx.beginPath();
      ctx.arc(p.x, p.y, 1 + front, 0, Math.PI * 2);
      ctx.fill();
      if (overlap) return;
      occupied.push(bounds);
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.shadowColor = '#103437';
      ctx.shadowBlur = 6;
      ctx.fillStyle = `rgba(${p.i%4===0?'162,221,202':'247,246,236'},${.24+front*.71})`;
      ctx.fillText(p.word, x, y);
      ctx.shadowBlur = 0;
    });
  }

  function tick(now) {
    frame = 0;
    if (!visible || paused || document.hidden) {
      last = 0;
      return;
    }
    const delta = last ? Math.min(now - last, 50) : 0;
    last = now;
    phase += delta * .000035;
    tiltX += (pointerX - tiltX) * .035;
    tiltY += (pointerY - tiltY) * .035;
    draw();
    frame = requestAnimationFrame(tick);
  }

  function run() {
    if (frame) cancelAnimationFrame(frame);
    frame = 0;
    last = 0;
    if (visible && !paused && !document.hidden) frame = requestAnimationFrame(tick);
    else draw();
  }

  function resize() {
    const rect = host.getBoundingClientRect();
    width = rect.width;
    height = rect.height;
    const ratio = Math.min(devicePixelRatio || 1, 2);
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    draw();
  }
  host.addEventListener('pointermove', event => {
    if (event.pointerType !== 'mouse' || paused) return;
    const rect = host.getBoundingClientRect();
    pointerX = (event.clientX - rect.left) / rect.width - .5;
    pointerY = (event.clientY - rect.top) / rect.height - .5;
  });
  host.addEventListener('pointerleave', () => {
    pointerX = 0;
    pointerY = 0;
  });
  button.addEventListener('click', () => {
    paused = !paused;
    syncButton();
    run();
  });
  reduced.addEventListener('change', () => {
    paused = reduced.matches;
    syncButton();
    run();
  });
  document.addEventListener('visibilitychange', run);
  new ResizeObserver(resize).observe(host);
  new IntersectionObserver(entries => {
    visible = entries[0].isIntersecting;
    run();
  }, {
    threshold: .05
  }).observe(host);
  resize();
  host.classList.add('cloud-ready');
  button.hidden = false;
  syncButton();
})();
