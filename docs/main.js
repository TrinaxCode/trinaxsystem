(function () {
  'use strict';

  var FALLBACK_INSTALL_COMMANDS = [
    'git clone https://github.com/TrinaxCode/trinaxsystem.git',
    'cd trinaxsystem',
    './install.sh'
  ].join('\n');

  var COPY_RESET_MS = 2400;

  var NORMAL_MESSAGES = {
    build: 'Antigravity y Codex construyen en paralelo.',
    review: 'Grok revisa los cambios desde otro proveedor.',
    done: 'Listo: Antigravity y Codex terminaron y Grok cerró la revisión. Claude quedó de suplente.'
  };

  var FAILURE_MESSAGES = {
    start: 'Antigravity y Codex comienzan en paralelo.',
    failover: 'Antigravity se quedó sin cuota. Claude entra de suplente y continúa Landing desde ese punto.',
    review: 'Grok revisa el trabajo completo desde otro proveedor.',
    done: 'Caída resuelta: Claude completó Landing sin detener a Codex y Grok cerró la revisión.'
  };

  function getInstallCommands() {
    var codeEl = document.getElementById('install-commands');
    if (codeEl && codeEl.textContent) {
      return codeEl.textContent.trim();
    }
    return FALLBACK_INSTALL_COMMANDS;
  }

  function copyWithFallback(text) {
    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      return navigator.clipboard.writeText(text).catch(function () {
        return legacyCopy(text);
      });
    }
    return legacyCopy(text);
  }

  function legacyCopy(text) {
    return new Promise(function (resolve, reject) {
      var textarea = document.createElement('textarea');
      textarea.value = text;
      textarea.setAttribute('readonly', '');
      textarea.style.position = 'fixed';
      textarea.style.top = '-9999px';
      textarea.style.left = '-9999px';
      document.body.appendChild(textarea);
      textarea.select();

      var ok = false;
      try {
        ok = document.execCommand('copy');
      } catch (_err) {
        ok = false;
      }
      document.body.removeChild(textarea);

      if (ok) {
        resolve();
      } else {
        reject(new Error('Clipboard copy failed'));
      }
    });
  }

  function announce(el, message) {
    if (!el) return;
    el.textContent = '';
    window.setTimeout(function () {
      el.textContent = message;
    }, 30);
  }

  function initCopyButtons() {
    var buttons = document.querySelectorAll('[data-copy-install]');
    var announcer = document.getElementById('copy-announcer');
    if (!buttons.length) return;

    buttons.forEach(function (button) {
      var resetTimer = null;
      var defaultLabel = button.getAttribute('data-default-label') || button.textContent.trim();

      button.addEventListener('click', function () {
        var commands = getInstallCommands();
        copyWithFallback(commands)
          .then(function () {
            button.textContent = 'Copiado';
            announce(announcer, 'Comandos de instalación copiados al portapapeles.');
            if (resetTimer !== null) {
              window.clearTimeout(resetTimer);
            }
            resetTimer = window.setTimeout(function () {
              button.textContent = defaultLabel;
              resetTimer = null;
            }, COPY_RESET_MS);
          })
          .catch(function () {
            announce(announcer, 'No se pudo copiar automáticamente. Selecciona los comandos en la sección de instalación.');
          });
      });
    });
  }

  function initScore() {
    var score = document.getElementById('score');
    var statusEl = document.getElementById('score-status');
    var replayBtn = document.getElementById('btn-replay');
    var failureBtn = document.getElementById('btn-failure');

    if (!score || !statusEl || !replayBtn || !failureBtn) return;

    var motionQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
    var activeTimers = [];
    var activeFrame = null;

    function prefersReducedMotion() {
      return motionQuery.matches;
    }

    function clearPlayback() {
      while (activeTimers.length) {
        window.clearTimeout(activeTimers.pop());
      }
      if (activeFrame !== null) {
        window.cancelAnimationFrame(activeFrame);
        activeFrame = null;
      }
    }

    function schedule(delayMs, fn) {
      var id = window.setTimeout(fn, delayMs);
      activeTimers.push(id);
    }

    function setPressed(mode) {
      replayBtn.setAttribute('aria-pressed', mode === 'normal' ? 'true' : 'false');
      failureBtn.setAttribute('aria-pressed', mode === 'failure' ? 'true' : 'false');
    }

    function showFinalNormal() {
      clearPlayback();
      score.dataset.mode = 'normal';
      score.dataset.phase = 'done';
      statusEl.textContent = NORMAL_MESSAGES.done;
      setPressed('normal');
    }

    function showFinalFailure() {
      clearPlayback();
      score.dataset.mode = 'failure';
      score.dataset.phase = 'done';
      statusEl.textContent = FAILURE_MESSAGES.done;
      setPressed('failure');
    }

    function playNormal() {
      clearPlayback();
      setPressed('normal');

      if (prefersReducedMotion()) {
        showFinalNormal();
        return;
      }

      score.dataset.mode = 'normal';
      score.dataset.phase = 'reset';
      void score.offsetWidth;

      activeFrame = window.requestAnimationFrame(function () {
        activeFrame = null;
        score.dataset.phase = 'build';
        statusEl.textContent = NORMAL_MESSAGES.build;

        schedule(2450, function () {
          score.dataset.phase = 'review';
          statusEl.textContent = NORMAL_MESSAGES.review;
        });

        schedule(3950, function () {
          score.dataset.phase = 'done';
          statusEl.textContent = NORMAL_MESSAGES.done;
        });
      });
    }

    function playFailure() {
      clearPlayback();
      setPressed('failure');

      if (prefersReducedMotion()) {
        showFinalFailure();
        return;
      }

      score.dataset.mode = 'failure';
      score.dataset.phase = 'reset';
      void score.offsetWidth;

      activeFrame = window.requestAnimationFrame(function () {
        activeFrame = null;
        score.dataset.phase = 'start';
        statusEl.textContent = FAILURE_MESSAGES.start;

        schedule(1280, function () {
          score.dataset.phase = 'failover';
          statusEl.textContent = FAILURE_MESSAGES.failover;
        });

        schedule(2800, function () {
          score.dataset.phase = 'review';
          statusEl.textContent = FAILURE_MESSAGES.review;
        });

        schedule(4200, function () {
          score.dataset.phase = 'done';
          statusEl.textContent = FAILURE_MESSAGES.done;
        });
      });
    }

    replayBtn.addEventListener('click', playNormal);
    failureBtn.addEventListener('click', playFailure);

    if (typeof motionQuery.addEventListener === 'function') {
      motionQuery.addEventListener('change', function (event) {
        if (event.matches) {
          if (score.dataset.mode === 'failure') {
            showFinalFailure();
          } else {
            showFinalNormal();
          }
        }
      });
    }

    // Play once automatically on initial load unless reduced motion is active.
    if (prefersReducedMotion()) {
      showFinalNormal();
    } else {
      playNormal();
    }
  }

  initCopyButtons();
  initScore();
})();
