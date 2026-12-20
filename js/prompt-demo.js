(function () {
  var promptEl = document.getElementById('prompt-text');
  var copyBtn = document.getElementById('prompt-copy-btn');
  var statusEl = document.getElementById('prompt-status');
  if (!promptEl || !copyBtn || !statusEl) return;

  var labelEl = copyBtn.querySelector('.prompt-copy-label');
  var resetTimer = null;

  copyBtn.hidden = false;

  function trySelectPromptText() {
    try {
      var selection = window.getSelection();
      if (!selection || !document.createRange) return false;
      var range = document.createRange();
      range.selectNodeContents(promptEl);
      selection.removeAllRanges();
      selection.addRange(range);
      return true;
    } catch (err) {
      return false;
    }
  }

  function focusPromptText() {
    try {
      promptEl.focus({ preventScroll: true });
    } catch (err) {
      try {
        promptEl.focus();
      } catch (focusErr) {
        // Ignore focus errors if the element cannot receive focus.
      }
    }
  }

  function showCopied() {
    if (labelEl) labelEl.textContent = 'Copied';
    statusEl.textContent = 'Prompt copied. Paste it into your coding agent.';
    resetTimer = window.setTimeout(function () {
      if (labelEl) labelEl.textContent = 'Copy prompt';
      statusEl.textContent = '';
      resetTimer = null;
    }, 2500);
  }

  function showManualFallback() {
    if (labelEl) labelEl.textContent = 'Copy prompt';
    trySelectPromptText();
    focusPromptText();
    statusEl.textContent = 'Clipboard access is unavailable. Select the prompt above and copy it manually.';
  }

  copyBtn.addEventListener('click', async function () {
    var text = promptEl.textContent;
    if (resetTimer) {
      window.clearTimeout(resetTimer);
      resetTimer = null;
    }

    try {
      var clipboard = navigator.clipboard;
      if (!clipboard || typeof clipboard.writeText !== 'function') {
        showManualFallback();
        return;
      }
      await clipboard.writeText(text);
      showCopied();
    } catch (err) {
      showManualFallback();
    }
  });
})();
