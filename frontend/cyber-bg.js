(() => {
  const main = document.getElementById('principal');
  if (!main || document.getElementById('cyberMatrix')) return;

  const canvas = document.createElement('canvas');
  canvas.id = 'cyberMatrix';
  canvas.className = 'cyber-canvas';
  canvas.setAttribute('aria-hidden', 'true');
  main.prepend(canvas);

  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  const chars = '0101010101ABCDEF0123456789<>[]{}/\\$#@';
  let width = 0;
  let height = 0;
  let columns = [];
  let lastFrame = 0;

  const fontSize = 13;
  const reducedMotion = window.matchMedia(
    '(prefers-reduced-motion: reduce)'
  ).matches;

  function resize() {
    const rect = main.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 1.5);

    width = rect.width;
    height = rect.height;

    canvas.width = Math.floor(width * dpr);
    canvas.height = Math.floor(height * dpr);
    canvas.style.width = width + 'px';
    canvas.style.height = height + 'px';

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const count = Math.ceil(width / fontSize);
    columns = Array.from({ length: count }, () => ({
      y: Math.random() * height / fontSize,
      speed: .25 + Math.random() * .85,
      length: 8 + Math.floor(Math.random() * 22)
    }));

    ctx.fillStyle = '#030914';
    ctx.fillRect(0, 0, width, height);
  }

  function draw(time) {
    if (reducedMotion) return;

    requestAnimationFrame(draw);

    if (time - lastFrame < 38) return;
    lastFrame = time;

    ctx.fillStyle = 'rgba(3, 9, 20, 0.13)';
    ctx.fillRect(0, 0, width, height);

    ctx.font = `${fontSize}px "JetBrains Mono", monospace`;
    ctx.textAlign = 'center';

    columns.forEach((column, index) => {
      const x = index * fontSize + fontSize / 2;
      const head = column.y * fontSize;

      for (let i = 0; i < column.length; i++) {
        const y = head - i * fontSize;
        if (y < 0 || y > height) continue;

        const intensity = 1 - i / column.length;

        if (i === 0) {
          ctx.fillStyle = '#b4eaff';
          ctx.shadowColor = '#168cff';
          ctx.shadowBlur = 12;
        } else {
          ctx.fillStyle = `rgba(30, 140, 255, ${intensity * .65})`;
          ctx.shadowBlur = 0;
        }

        const char = chars[Math.floor(Math.random() * chars.length)];
        ctx.fillText(char, x, y);
      }

      ctx.shadowBlur = 0;

      column.y += column.speed;

      if (head - column.length * fontSize > height) {
        column.y = -Math.random() * 40;
        column.speed = .25 + Math.random() * .85;
        column.length = 8 + Math.floor(Math.random() * 22);
      }
    });

    // Subtle digital data streams
    ctx.font = '9px "JetBrains Mono", monospace';
    ctx.fillStyle = 'rgba(46, 145, 255, 0.12)';

    for (let i = 0; i < 5; i++) {
      const x = (i + 1) * width / 6;
      const y = (time * .025 + i * 137) % height;

      ctx.fillText(
        '0x' + Math.floor(Math.random() * 65535)
          .toString(16).toUpperCase().padStart(4, '0'),
        x,
        y
      );
    }
  }

  resize();

  if (!reducedMotion) {
    requestAnimationFrame(draw);
  }

  window.addEventListener('resize', resize);

  if (window.ResizeObserver) {
    new ResizeObserver(resize).observe(main);
  }
})();
