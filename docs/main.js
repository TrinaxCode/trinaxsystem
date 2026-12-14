(() => {
  'use strict';

  const $ = (id) => document.getElementById(id);
  const root = document.documentElement;
  root.classList.add('js');

  const TEXT = {
    es: {
      pause: 'Pausar movimiento',
      resume: 'Activar movimiento',
      doneAfterFall: (agent) => `Listo. ${agent} se cayó y nadie tuvo que empezar de cero.`,
      done: 'Listo. Nadie falló esta vez. Tócalo de nuevo y tumba a uno.',
      reviewing: 'Grok revisa lo que escribieron los otros dos.',
      building: 'Antigravity y Codex construyen a la vez. Tumba a uno.',
      noQuota: 'Sin cuota',
      takeover: (agent, task) => `${agent} se quedó sin cuota. Claude retoma ${task} desde ahí.`,
      installWindows: 'Instalar en Windows',
      copy: 'Copiar',
      copied: 'Copiado',
      copiedStatus: 'Comandos copiados.',
      selected: 'Seleccionado',
      selectedStatus: 'No se pudo copiar. Los comandos quedaron seleccionados.',
    },
    en: {
      pause: 'Pause motion',
      resume: 'Resume motion',
      doneAfterFall: (agent) => `Done. ${agent} went down and nobody had to start over.`,
      done: 'Done. Nobody failed this time. Play it again and knock one out.',
      reviewing: 'Grok reviews what the other two wrote.',
      building: 'Antigravity and Codex build at the same time. Knock one out.',
      noQuota: 'No quota',
      takeover: (agent, task) => `${agent} ran out of quota. Claude picks up ${task} from there.`,
      installWindows: 'Install on Windows',
      copy: 'Copy',
      copied: 'Copied',
      copiedStatus: 'Commands copied.',
      selected: 'Selected',
      selectedStatus: 'Could not copy. The commands are selected.',
    },
  };
  const text = TEXT[root.lang] || TEXT.es;

  /* One switch for everything that moves on its own. */
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let moving = !reduced.matches;
  const listeners = [];
  const onMotion = (fn) => listeners.push(fn);
  const setMotion = (on) => {
    moving = on;
    root.classList.toggle('still', !on);
    $('motion').textContent = on ? text.pause : text.resume;
    listeners.forEach((fn) => fn(on));
  };
  $('motion').hidden = false;
  $('motion').addEventListener('click', () => setMotion(!moving));
  reduced.addEventListener('change', () => setMotion(!reduced.matches));

  const whenSeen = (element, fn, threshold = 0.35) => {
    const observer = new IntersectionObserver((entries) => {
      if (!entries.some((entry) => entry.isIntersecting)) return;
      observer.disconnect();
      fn();
    }, { threshold });
    observer.observe(element);
  };

  /* Hero: grainy notes cross the baton and light up. The pointer moves the baton. */
  function hero() {
    const canvas = $('score-canvas');
    const stage = canvas.parentElement;
    const baton = $('baton');
    const context = canvas.getContext('2d');
    if (!context) return;

    const CELL = 3;
    const SPEED = 92;
    const COLORS = [[255, 77, 104], [23, 195, 162], [255, 178, 46], [115, 137, 255]];
    let seed = 7;
    const random = () => {
      seed = (seed * 1664525 + 1013904223) % 4294967296;
      return seed / 4294967296;
    };
    const SIZE = 128;
    const grain = new Float32Array(SIZE * SIZE).map(random);
    const LOOP = 2600;
    const notes = [];
    for (let lane = 0; lane < 4; lane++) {
      let x = lane * 130;
      while (x < LOOP - 120) {
        const width = Math.min(120 + random() * 400, LOOP - 40 - x);
        notes.push({ lane, x, width, shape: Math.floor(random() * 3), lit: 0, over: false });
        x += width + 36 + random() * 150;
      }
    }

    let width = 0, height = 0, image = null, wide = true;
    let batonX = 0, target = null, last = 0, clock = 0, visible = true, frame = 0;

    const resize = () => {
      const box = stage.getBoundingClientRect();
      wide = innerWidth >= 860;
      width = Math.max(1, Math.ceil(box.width / CELL));
      height = Math.max(1, Math.ceil(box.height / CELL));
      canvas.width = width;
      canvas.height = height;
      image = context.createImageData(width, height);
      if (!batonX || target === null) batonX = box.width * 0.68;
      draw(0);
    };

    const draw = (elapsed) => {
      const data = image.data;
      data.fill(0);
      const pixelWidth = width * CELL;
      const goal = target === null ? pixelWidth * (0.68 + 0.1 * Math.sin(clock * 0.35)) : target;
      batonX += (goal - batonX) * Math.min(1, elapsed * 7);
      baton.style.transform = `translateX(${batonX.toFixed(1)}px)`;

      const laneHeight = height / 4;
      const shift = (clock * SPEED) % LOOP;
      const flicker = Math.floor(clock * 9) * 37;
      for (const note of notes) {
        let left = note.x - shift;
        if (left + note.width < 0) left += LOOP;
        const over = left <= batonX && left + note.width >= batonX;
        note.lit = over ? Math.min(1, note.lit + elapsed * 9) : Math.max(0, note.lit - elapsed * 1.5);
        if (left > pixelWidth) continue;

        const [red, green, blue] = COLORS[note.lane];
        const x0 = Math.floor(left / CELL);
        const cells = Math.floor(note.width / CELL);
        const y0 = Math.floor(note.lane * laneHeight + laneHeight * 0.2);
        const y1 = Math.floor((note.lane + 1) * laneHeight - laneHeight * 0.2);
        for (let i = Math.max(0, -x0); i < cells && x0 + i < width; i++) {
          const u = i / cells;
          const base = note.shape === 0 ? u : note.shape === 1 ? 1 - u : 1 - Math.abs(u - 0.5) * 2;
          const screen = (x0 + i) / width;
          const reach = wide ? Math.min(1, Math.max(0, (screen - 0.43) / 0.25)) : 1;
          if (!reach) continue;
          const near = Math.exp(-Math.abs((x0 + i) * CELL - batonX) / 70);
          const density = (0.16 + base * 0.66 + note.lit * 0.5) * reach * reach;
          const white = note.lit * near * 0.75;
          const dim = 0.5 + base * 0.35 + note.lit * 0.5;
          for (let y = y0; y < y1; y++) {
            const cell = ((y * SIZE + i * 7) % grain.length + ((i & 127) * SIZE)) % grain.length;
            const threshold = (grain[cell] + (grain[(cell + flicker) % grain.length] - 0.5) * 0.16);
            if (threshold > density) continue;
            const at = (y * width + x0 + i) * 4;
            const light = Math.min(1, dim);
            data[at] = (red + (255 - red) * white) * light;
            data[at + 1] = (green + (255 - green) * white) * light;
            data[at + 2] = (blue + (255 - blue) * white) * light;
            data[at + 3] = 255;
          }
        }
      }
      context.putImageData(image, 0, 0);
    };

    const tick = (now) => {
      frame = 0;
      if (!moving || !visible) return;
      if (now - last >= 30) {
        const elapsed = Math.min(0.1, (now - last) / 1000);
        last = now;
        clock += elapsed;
        draw(elapsed);
      }
      frame = requestAnimationFrame(tick);
    };
    const start = () => {
      if (frame || !moving || !visible) return;
      last = performance.now();
      frame = requestAnimationFrame(tick);
    };

    const section = stage.parentElement;
    section.addEventListener('pointermove', (event) => {
      if (event.pointerType === 'mouse') target = event.clientX - stage.getBoundingClientRect().left;
    });
    section.addEventListener('pointerleave', () => { target = null; });
    new ResizeObserver(resize).observe(stage);
    new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; start(); }).observe(stage);
    onMotion(start);
    resize();
    for (const note of notes) note.lit = note.x <= batonX && note.x + note.width >= batonX ? 1 : 0;
    draw(0);
    start();
  }

  /* Video: plays muted while in view; the chapters follow it and jump to their moment. */
  function film() {
    const video = $('film');
    const sound = $('sound');
    const items = [...$('chapters').children];
    const lastEnd = Number($('chapters').dataset.end);
    const from = items.map((item) => Number(item.dataset.from));
    let chosen = false; // the visitor took control: stop automatic playback
    let automatic = false;

    const play = () => video.play().catch(() => {});
    const withSound = (second) => {
      chosen = true;
      video.muted = false;
      video.loop = false;
      sound.hidden = true;
      const go = () => { video.currentTime = second; play(); };
      if (video.readyState > 0) go();
      else {
        video.addEventListener('loadedmetadata', go, { once: true });
        video.load();
      }
    };

    items.forEach((item, index) => {
      const title = item.querySelector('h3');
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = title.textContent;
      title.replaceChildren(button);
      button.addEventListener('click', () => withSound(from[index]));
    });
    sound.hidden = false;
    sound.addEventListener('click', () => withSound(0));

    const follow = () => {
      const time = video.currentTime;
      items.forEach((item, index) => {
        const end = from[index + 1] ?? lastEnd;
        const done = Math.min(1, Math.max(0, (time - from[index]) / (end - from[index])));
        item.style.setProperty('--done', done.toFixed(3));
      });
      if (!video.paused) requestAnimationFrame(follow);
    };
    video.addEventListener('play', follow);
    video.addEventListener('seeked', follow);
    video.addEventListener('volumechange', () => {
      if (!video.muted) { chosen = true; video.loop = false; sound.hidden = true; }
    });
    video.addEventListener('pause', () => { if (!automatic) chosen = true; automatic = false; });

    let inView = false;
    const update = () => {
      if (chosen) return;
      if (inView && moving) {
        video.muted = true;
        video.loop = true;
        play();
      } else if (!video.paused) {
        automatic = true;
        video.pause();
      }
    };
    new IntersectionObserver(([entry]) => { inView = entry.isIntersecting; update(); }, { threshold: 0.4 }).observe(video);
    onMotion(update);
  }

  /* Simulation: the visitor takes one agent down and the stand-in continues. */
  function simulation() {
    const lanes = $('lanes');
    const status = $('play-status');
    const replay = $('replay');
    const knock = $('knock');
    const spare = lanes.querySelector('.spare');
    const standInTrack = spare.parentElement;
    const notes = [...lanes.querySelectorAll('button.note')].map((element) => ({
      element,
      agent: element.dataset.agent,
      task: element.dataset.task,
      start: Number(element.dataset.start),
      end: Number(element.dataset.end),
    }));
    const original = notes.map(({ start, end }) => ({ start, end }));
    const review = notes[2];
    const beat = document.createElement('div');
    beat.className = 'beat';
    lanes.append(beat);
    $('play-actions').hidden = false;

    const LENGTH = 11000;
    let position = 0, standIn = null, fallen = null, frame = 0, last = 0, started = false;
    const say = (text) => { if (status.textContent !== text) status.textContent = text; };

    const place = (note) => {
      note.element.style.setProperty('--s', note.start.toFixed(4));
      note.element.style.setProperty('--e', note.end.toFixed(4));
    };
    const render = () => {
      beat.style.setProperty('--p', position.toFixed(4));
      for (const note of [...notes, standIn].filter(Boolean)) {
        const progress = Math.min(1, Math.max(0, (position - note.start) / (note.end - note.start)));
        note.element.style.setProperty('--now', progress.toFixed(4));
        const label = Math.min(0.5, 0.1 / (note.end - note.start));
        note.element.classList.toggle('begun', progress > label);
        const live = !fallen && note !== standIn && progress > 0 && progress < 1;
        if (note !== standIn) {
          note.element.classList.toggle('live', live);
          note.element.disabled = !live;
        }
      }
      knock.disabled = Boolean(fallen) || position >= notes[0].end;
      if (position >= 1) {
        say(fallen ? text.doneAfterFall(fallen.agent) : text.done);
      } else if (!fallen) {
        say(position >= review.start ? text.reviewing : text.building);
      }
    };

    const fall = (note) => {
      if (fallen || position <= note.start || position >= note.end) return;
      fallen = note;
      const pending = note.end - position;
      const begin = position + 0.015;
      note.end = Math.max(position, note.start + 0.03);
      place(note);
      note.element.classList.add('dead');
      const tag = document.createElement('span');
      tag.className = 'tag';
      tag.textContent = text.noQuota;
      tag.style.left = `${note.end * 100}%`;
      if (note.end > 0.82) { tag.style.left = 'auto'; tag.style.right = `${(1 - note.start) * 100 + 2}%`; }
      note.element.parentElement.append(tag);

      const element = document.createElement('span');
      element.className = 'note';
      element.textContent = note.task;
      standInTrack.append(element);
      spare.hidden = true;
      standIn = { element, start: begin, end: Math.min(1, begin + Math.max(pending, 0.06)) };
      place(standIn);
      if (note !== review) {
        review.start = Math.max(review.start, standIn.end + 0.02);
        place(review);
      }
      say(text.takeover(note.agent, note.task));
      render();
    };

    const reset = () => {
      notes.forEach((note, index) => {
        Object.assign(note, original[index]);
        note.element.classList.remove('dead');
        place(note);
      });
      lanes.querySelectorAll('.tag').forEach((tag) => tag.remove());
      standIn?.element.remove();
      standIn = null;
      fallen = null;
      spare.hidden = false;
      position = 0;
    };

    const tick = (now) => {
      position = Math.min(1, position + Math.min(100, now - last) / LENGTH);
      last = now;
      render();
      frame = position < 1 ? requestAnimationFrame(tick) : 0;
    };
    const run = () => {
      started = true;
      cancelAnimationFrame(frame);
      last = performance.now();
      frame = requestAnimationFrame(tick);
    };

    notes.forEach((note) => note.element.addEventListener('click', () => fall(note)));
    replay.addEventListener('click', () => {
      reset();
      if (moving) run();
      else { position = 1; render(); }
    });
    knock.addEventListener('click', () => {
      if (moving) {
        if (position < 0.06) position = 0.25;
        fall(notes[0]);
        if (!frame) run();
      } else {
        reset();
        position = 0.3;
        fall(notes[0]);
        position = 1;
        render();
      }
    });
    onMotion((on) => {
      if (on || !started) return;
      cancelAnimationFrame(frame);
      frame = 0;
      position = 1;
      render();
    });
    render();
    whenSeen(lanes, () => {
      if (moving) run();
      else { position = 1; started = true; render(); knock.disabled = false; }
    });
  }

  /* The exchange appears line by line, once. */
  function terminal() {
    const term = $('term');
    if (!moving) return;
    term.classList.add('typing');
    const lines = [...term.children];
    const finish = () => { term.classList.remove('typing'); lines.forEach((line) => line.classList.remove('on')); };
    onMotion((on) => { if (!on) finish(); });
    whenSeen(term, () => {
      let wait = 0;
      lines.forEach((line, index) => {
        setTimeout(() => line.classList.add('on'), wait);
        wait += index === 0 ? 900 : line.classList.contains('pick') ? 260 : 620;
      });
      setTimeout(finish, wait);
    }, 0.25);
  }

  function install() {
    const tabs = [...$('tabs').children];
    const panels = tabs.map((tab) => $(tab.getAttribute('aria-controls')));
    const select = (index, focus) => {
      tabs.forEach((tab, i) => {
        tab.setAttribute('aria-selected', String(i === index));
        tab.tabIndex = i === index ? 0 : -1;
        panels[i].hidden = i !== index;
      });
      if (focus) tabs[index].focus();
    };
    tabs.forEach((tab, index) => {
      panels[index].setAttribute('role', 'tabpanel');
      tab.addEventListener('click', () => select(index));
      tab.addEventListener('keydown', (event) => {
        if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') select(1 - index, true);
      });
    });
    $('tabs').hidden = false;
    const platform = navigator.userAgentData?.platform || navigator.platform || '';
    const windows = /^win/i.test(platform);
    select(windows ? 1 : 0);
    if (windows) $('hero-install').textContent = text.installWindows;

    document.querySelectorAll('.copy').forEach((button) => {
      button.hidden = false;
      button.addEventListener('click', async () => {
        const code = button.parentElement.querySelector('code');
        try {
          await navigator.clipboard.writeText(code.textContent);
          button.textContent = text.copied;
          $('copy-status').textContent = text.copiedStatus;
        } catch {
          getSelection().selectAllChildren(code);
          button.textContent = text.selected;
          $('copy-status').textContent = text.selectedStatus;
        }
        setTimeout(() => { button.textContent = text.copy; $('copy-status').textContent = ''; }, 2400);
      });
    });
  }

  whenSeen($('run'), () => $('run').classList.add('seen'));
  hero();
  film();
  simulation();
  terminal();
  install();
  if (!moving) setMotion(false);
})();
