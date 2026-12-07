document.addEventListener('DOMContentLoaded', () => {
  /* ===== I18n (textContent-safe) ===== */
  let currentLang = ['en', 'id'].includes(localStorage.getItem('gc-lang'))
    ? localStorage.getItem('gc-lang') : 'id';
  const staticMode = Boolean(window.__GC_API_BASE__);
  const boundLangButtons = new WeakSet();

  const printDateEl = document.getElementById('print-date');

  function setPrintDate() {
    if (!printDateEl) return;
    try {
      printDateEl.textContent = new Intl.DateTimeFormat(
        currentLang === 'en' ? 'en-US' : 'id-ID',
        { dateStyle: 'long', timeStyle: 'short' }
      ).format(new Date());
    } catch (_) {
      printDateEl.textContent = new Date().toLocaleString();
    }
  }

  function translateAll(lang) {
    document.querySelectorAll('[data-id]').forEach(el => {
      const value = el.getAttribute('data-' + lang) || el.getAttribute('data-id');
      el.textContent = value;
    });
    document.querySelectorAll('[data-ph-id]').forEach(el => {
      el.placeholder = el.getAttribute('data-ph-' + lang) || el.getAttribute('data-ph-id') || '';
    });
    document.querySelectorAll('[data-aria-id]').forEach(el => {
      el.setAttribute('aria-label',
        el.getAttribute('data-aria-' + lang) || el.getAttribute('data-aria-id') || '');
    });
    document.querySelectorAll('.m-movement-badge').forEach(el => {
      const key = (el.dataset.mtype || '').trim().toLowerCase();
      if (!el.dataset.gcIdLabel) el.dataset.gcIdLabel = el.textContent;
      if (lang === 'en' && MOVEMENT_EN[key]) {
        el.textContent = MOVEMENT_EN[key];
      } else if (el.dataset.gcIdLabel) {
        el.textContent = el.dataset.gcIdLabel;
      }
    });
    document.documentElement.lang = lang;
    document.documentElement.removeAttribute('data-i18n-pending');
    document.querySelectorAll('.lang-btn').forEach(b => {
      b.classList.toggle('active', b.dataset.lang === lang);
      b.setAttribute('aria-pressed', String(b.dataset.lang === lang));
    });
  }

  function applyLanguage(nextLang) {
    currentLang = ['en', 'id'].includes(nextLang) ? nextLang : 'id';
    localStorage.setItem('gc-lang', currentLang);
    translateAll(currentLang);
    if (typeof refreshDynamicText === 'function') refreshDynamicText();
    if (typeof refreshUploadTexts === 'function') refreshUploadTexts();
    setPrintDate();
    document.dispatchEvent(new CustomEvent('gc:langchange', {
      detail: { lang: currentLang }
    }));
  }

  function bindLangButtons(root) {
    (root || document).querySelectorAll('.lang-btn').forEach(btn => {
      if (boundLangButtons.has(btn)) return;
      boundLangButtons.add(btn);
      btn.addEventListener('click', () => {
        currentLang = btn.dataset.lang;
        applyLanguage(currentLang);
      });
    });
  }

  translateAll(currentLang);
  setPrintDate();
  window.addEventListener('beforeprint', setPrintDate);
  bindLangButtons();

  /* ===== Modal helpers (focus trap + focus restore) ===== */
  const FOCUSABLE_SEL = 'a[href], button:not([disabled]), input:not([disabled]),'
    + ' select:not([disabled]), textarea:not([disabled]),'
    + ' [tabindex]:not([tabindex="-1"])';
  let activeModal = null;

  function modalFocusables(modal) {
    return Array.from(modal.querySelectorAll(FOCUSABLE_SEL))
      .filter(el => el.offsetParent !== null);
  }

  function openModal(modal, focusEl) {
    if (!modal || modal === activeModal) return;
    modal._lastTrigger = document.activeElement;
    activeModal = modal;
    modal.classList.add('open');
    modal.setAttribute('aria-hidden', 'false');
    document.body.style.overflow = 'hidden';
    const target = focusEl || modalFocusables(modal)[0];
    if (target) target.focus();
  }

  function closeModal(modal) {
    if (!modal) return;
    modal.classList.remove('open');
    modal.setAttribute('aria-hidden', 'true');
    document.body.style.overflow = '';
    if (activeModal === modal) activeModal = null;
    const trigger = modal._lastTrigger;
    modal._lastTrigger = null;
    if (trigger && typeof trigger.focus === 'function'
        && (modal.contains(document.activeElement)
            || document.activeElement === document.body)) {
      trigger.focus();
    }
  }

  /* ===== Account menu ===== */
  let accountWrap = null;
  let accountTrigger = null;
  let accountMenu = null;
  const boundAccountTriggers = new WeakSet();

  function setAccountMenu(open) {
    if (!accountWrap || !accountTrigger || !accountMenu) return;
    accountMenu.hidden = !open;
    accountTrigger.setAttribute('aria-expanded', String(open));
    accountWrap.classList.toggle('is-open', open);
  }

  function bindAccountMenu() {
    accountWrap = document.querySelector('[data-account]');
    accountTrigger = accountWrap
      ? accountWrap.querySelector('[data-account-trigger]') : null;
    accountMenu = accountWrap
      ? accountWrap.querySelector('[data-account-menu]') : null;
    if (accountTrigger && !boundAccountTriggers.has(accountTrigger)) {
      boundAccountTriggers.add(accountTrigger);
      accountTrigger.addEventListener('click', (e) => {
        e.stopPropagation();
        setAccountMenu(accountMenu.hidden);
      });
    }
  }

  bindAccountMenu();
  document.addEventListener('click', (e) => {
    if (accountWrap && accountMenu && !accountMenu.hidden
        && !accountWrap.contains(e.target)) {
      setAccountMenu(false);
    }
  });
  document.addEventListener('focusin', (e) => {
    if (accountWrap && accountMenu && !accountMenu.hidden
        && !accountWrap.contains(e.target)) {
      setAccountMenu(false);
    }
  });

  /* Escape menutup modal aktif; Tab/Shift+Tab dipagari di dalam modal. */
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      if (accountMenu && !accountMenu.hidden) {
        setAccountMenu(false);
        if (accountTrigger) accountTrigger.focus();
        return;
      }
      if (activeModal) {
        e.preventDefault();
        closeModal(activeModal);
      }
      return;
    }
    if (e.key !== 'Tab' || !activeModal) return;
    const items = modalFocusables(activeModal);
    if (!items.length) {
      e.preventDefault();
      return;
    }
    const first = items[0];
    const last = items[items.length - 1];
    const inside = activeModal.contains(document.activeElement);
    if (!inside || (e.shiftKey && document.activeElement === first)) {
      e.preventDefault();
      last.focus();
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault();
      first.focus();
    }
  });

  /* ===== Contact dialog ===== */
  const contactModal = document.getElementById('contact-modal');
  document.querySelectorAll('[data-contact-open]').forEach(btn => {
    btn.addEventListener('click', () => openModal(contactModal));
  });
  document.querySelectorAll('[data-contact-close]').forEach(el => {
    el.addEventListener('click', () => closeModal(contactModal));
  });

  /* ===== Home: movement carousel + variation dialog ===== */
  const groupsDataEl = document.getElementById('groups-data');
  let groups = [];
  if (groupsDataEl) {
    try { groups = JSON.parse(groupsDataEl.textContent || '[]'); } catch (_) { groups = []; }
  }

  const selections = {};
  const movementInput = document.getElementById('selectedMovement');

  function firstSelectedSlug() {
    for (const group of groups) {
      const picked = selections[group.id] || [];
      if (picked.length) return picked[0];
    }
    return movementInput ? movementInput.value : 'squat_standard';
  }

  function refreshDynamicText() {
    document.querySelectorAll('[data-selected-label]').forEach(el => {
      const card = el.closest('.movement-card');
      const group = groups.find(g => g.id === card?.dataset.group);
      if (!group) return;
      const picked = (selections[group.id] || [])
        .map(slug => {
          const ex = group.exercises.find(e => e.slug === slug);
          return (currentLang === 'en' ? ex?.name_en : ex?.name_id) || slug;
        });
      el.textContent = picked.length ? picked.join(' \u00b7 ') : T[currentLang].selectedEmpty;
      el.title = picked.join(', ');
    });
    document.querySelectorAll('[data-select-group]').forEach(btn => {
      const picked = (selections[btn.dataset.selectGroup] || []).length;
      btn.textContent = picked ? T[currentLang].selected : T[currentLang].select;
      btn.classList.toggle('btn-selected', picked > 0);
      btn.classList.toggle('btn-fitness', picked === 0);
      const card = btn.closest('.movement-card');
      if (card) card.classList.toggle('is-selected', picked > 0);
    });
    if (movementInput) movementInput.value = firstSelectedSlug();
  }

  /* Carousel (Embla via CDN) */
  const viewport = document.querySelector('[data-carousel-viewport]');
  let emblaApi = null;
  if (viewport && typeof EmblaCarousel !== 'undefined') {
    emblaApi = EmblaCarousel(viewport, {
      align: 'start',
      slidesToScroll: 4,
      containScroll: 'trimSnaps',
      breakpoints: {
        '(max-width: 1050px)': { slidesToScroll: 3 },
        '(max-width: 700px)': { slidesToScroll: 1 }
      }
    });
    const pagination = document.querySelector('[data-carousel-pagination]');
    if (pagination) {
      const renderDots = () => {
        const snaps = emblaApi.scrollSnapList();
        pagination.innerHTML = '';
        snaps.forEach((_, index) => {
          const dot = document.createElement('button');
          dot.type = 'button';
          dot.className = 'btn btn-ghost pagination-button';
          dot.setAttribute('aria-label', 'Movement page ' + (index + 1));
          dot.setAttribute('aria-current', String(index === emblaApi.selectedScrollSnap()));
          dot.innerHTML = '<span></span>';
          dot.addEventListener('click', () => emblaApi.scrollTo(index));
          pagination.appendChild(dot);
        });
      };
      const onUpdate = () => {
        renderDots();
        if (typeof refreshDynamicText === 'function') refreshDynamicText();
      };
      emblaApi.on('select', onUpdate);
      emblaApi.on('reInit', onUpdate);
      emblaApi.on('init', onUpdate);
      renderDots();
    }
  }

  /* Variation dialog */
  const variationModal = document.getElementById('variation-dialog');
  const variationTitle = document.getElementById('variation-title');
  const variationSub = document.querySelector('[data-variation-sub]');
  const exerciseList = document.querySelector('[data-exercise-list]');
  const confirmBtn = document.querySelector('[data-variation-confirm]');
  let activeGroup = null;
  let draft = '';

  function renderExerciseList() {
    if (!exerciseList || !activeGroup) return;
    exerciseList.innerHTML = '';
    if (!activeGroup.exercises.length) {
      const empty = document.createElement('p');
      empty.className = 'empty-msg';
      empty.textContent = T[currentLang].noExercises;
      exerciseList.appendChild(empty);
      return;
    }
    activeGroup.exercises.forEach(ex => {
      const label = currentLang === 'en' ? ex.name_en : ex.name_id;
      const chosen = draft === ex.slug;
      const item = document.createElement('div');
      item.className = 'exercise-item';
      item.innerHTML = `
        <p class="exercise-name"></p>
        <button type="button" class="exercise-select" aria-pressed="${chosen}"></button>`;
      item.querySelector('.exercise-name').textContent = label;
      const btn = item.querySelector('button');
      btn.textContent = chosen ? T[currentLang].selected : T[currentLang].select;
      btn.classList.toggle('is-selected', chosen);
      const select = () => {
        draft = ex.slug;
        renderExerciseList();
      };
      btn.setAttribute('aria-label', label);
      btn.addEventListener('click', (e) => { e.stopPropagation(); select(); });
      item.addEventListener('click', select);
      exerciseList.appendChild(item);
    });
  }

  function openVariation(groupId) {
    activeGroup = groups.find(g => g.id === groupId);
    if (!activeGroup) return;
    draft = (selections[activeGroup.id] || [])[0] || '';
    variationTitle.textContent = activeGroup.name;
    variationSub.textContent = T[currentLang].variationsSub;
    const confirmLabel = document.querySelector('[data-confirm-label]');
    if (confirmLabel) confirmLabel.textContent = T[currentLang].confirm;
    const cancelBtn = document.querySelector('#variation-dialog .variation-cancel');
    if (cancelBtn) cancelBtn.textContent = T[currentLang].cancel;
    renderExerciseList();
    openModal(variationModal);
  }

  document.querySelectorAll('[data-select-group]').forEach(btn => {
    btn.addEventListener('click', () => openVariation(btn.dataset.selectGroup));
  });
  document.querySelectorAll('[data-variation-close]').forEach(el => {
    el.addEventListener('click', () => closeModal(variationModal));
  });
  if (confirmBtn) {
    confirmBtn.addEventListener('click', () => {
      if (!activeGroup || !draft) return;
      selections[activeGroup.id] = [draft];
      closeModal(variationModal);
      refreshDynamicText();
    });
  }

  /* ===== Upload & Analyze (AJAX + preview + progress) ===== */
  const videoInput = document.getElementById('videoInput');
  const dropZone = document.getElementById('dropZone');
  const fileNameEl = document.querySelector('[data-file-name]');
  const fileMetaEl = document.querySelector('[data-file-meta]');
  const uploadPreview = document.querySelector('[data-upload-preview]');
  const previewContainer = document.getElementById('preview-container');
  const recordingLayout = document.querySelector('.recording-layout');
  const uploadError = document.getElementById('upload-error');
  const btnSelect = document.getElementById('btnSelect');
  const btnConfirmAnalyze = document.getElementById('btn-confirm-analyze');
  const btnCancelPreview = document.getElementById('btn-cancel-preview');
  const progressWrapper = document.getElementById('progress-wrapper');
  const progressText = document.getElementById('progress-text');
  const progressFill = document.getElementById('progress-fill');
  const csrfMeta = document.querySelector('meta[name="csrf-token"]');

  let selectedFile = null;
  let previewUrl = null;

  function refreshUploadTexts() {
    if (fileNameEl) {
      fileNameEl.textContent = fileNameEl.getAttribute('data-' + currentLang) || fileNameEl.getAttribute('data-id');
    }
    if (fileMetaEl) {
      fileMetaEl.textContent = fileMetaEl.getAttribute('data-' + currentLang) || fileMetaEl.getAttribute('data-id');
    }
    if (btnSelect) btnSelect.textContent = T[currentLang].seeFiles;
  }

  function showUploadError(msg) {
    if (!uploadError) return;
    uploadError.textContent = msg;
    uploadError.hidden = !msg;
  }

  function chooseFile(next) {
    if (!next) return;
    const isVideo = next.type.startsWith('video/')
      || (!next.type && /\.(mp4|mov|webm|m4v|avi)$/i.test(next.name));
    if (!isVideo) {
      showUploadError(T[currentLang].dropInvalid);
      return;
    }
    showUploadError('');
    selectedFile = next;
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = URL.createObjectURL(next);
    if (uploadPreview) uploadPreview.src = previewUrl;
    if (dropZone) dropZone.hidden = true;
    if (previewContainer) previewContainer.hidden = false;
    if (recordingLayout) recordingLayout.classList.add('is-previewing');
    refreshUploadTexts();
  }

  function clearFile() {
    if (previewUrl) { URL.revokeObjectURL(previewUrl); previewUrl = null; }
    selectedFile = null;
    if (uploadPreview) uploadPreview.src = '';
    if (dropZone) dropZone.hidden = false;
    if (previewContainer) previewContainer.hidden = true;
    if (recordingLayout) recordingLayout.classList.remove('is-previewing');
    if (videoInput) videoInput.value = '';
    showUploadError('');
    refreshUploadTexts();
  }

  function resetProgressUI() {
    if (!progressFill) return;
    progressFill.classList.add('indeterminate');
    progressFill.style.width = '';
    progressText.textContent = progressText.getAttribute('data-' + currentLang) || progressText.getAttribute('data-id');
  }

  function updateProgressUI(done, total) {
    if (!total) return;
    progressFill.classList.remove('indeterminate');
    progressFill.style.width = ((done / total) * 100).toFixed(1) + '%';
    progressText.textContent = (progressText.getAttribute('data-frames-' + currentLang) || '{done}/{total} frames')
      .replace('{done}', done).replace('{total}', total);
  }

  async function analyzeFile(file) {
    if (!movementInput || !movementInput.value) {
      showUploadError(T[currentLang].noMovement);
      return;
    }
    if (window.GCStatic && typeof window.GCStatic.analyzeFile === 'function') {
      return window.GCStatic.analyzeFile(file);
    }
    showUploadError('');
    progressWrapper.style.display = 'block';
    progressWrapper.scrollIntoView({ behavior: 'smooth', block: 'center' });
    resetProgressUI();

    const jobId = Date.now().toString();
    const fd = new FormData();
    fd.append('video', file);
    fd.append('job_id', jobId);
    fd.append('movement_type', movementInput.value);

    let progressTimer = null;
    try {
      progressTimer = setInterval(async () => {
        try {
          const pr = await fetch('/progress/' + jobId);
          if (!pr.ok) return;
          const pj = await pr.json();
          updateProgressUI(pj.done, pj.total);
        } catch (_) { /* transient network noise — keep polling */ }
      }, 500);

      const res = await fetch('/analyze', {
        method: 'POST',
        headers: { 'X-CSRFToken': csrfMeta ? csrfMeta.content : '' },
        body: fd
      });
      if (res.redirected) { window.location.href = res.url; return; }
      let data = null;
      try { data = await res.json(); } catch (_) { /* not JSON */ }

      if (!res.ok || !data || data.error) {
        const key = data && data.error_key;
        const localized = key ? T[currentLang]['err_' + key] : null;
        if (localized) throw new Error(localized);
        throw new Error(
          data && data.error ? T[currentLang].errPrefix + data.error : 'HTTP ' + res.status
        );
      }

      const resultJobId = data.job_id;
      if (!resultJobId) throw new Error(T[currentLang].noJobId);
      window.location.href = '/result/' + resultJobId;
    } catch (err) {
      showUploadError(T[currentLang].errPrefix + err.message);
    } finally {
      clearInterval(progressTimer);
      resetProgressUI();
      clearFile();
      progressWrapper.style.display = 'none';
    }
  }

  if (btnSelect && videoInput) {
    btnSelect.addEventListener('click', () => videoInput.click());
  }
  if (btnConfirmAnalyze) {
    btnConfirmAnalyze.addEventListener('click', () => {
      if (!selectedFile) return;
      if (!movementInput || !movementInput.value) {
        showUploadError(T[currentLang].noMovement);
        return;
      }
      const file = selectedFile;
      clearFile();
      analyzeFile(file);
    });
  }
  if (btnCancelPreview) btnCancelPreview.addEventListener('click', clearFile);
  if (videoInput) {
    videoInput.addEventListener('change', (e) => {
      chooseFile(e.target.files && e.target.files[0]);
      e.target.value = '';
    });
  }

  if (dropZone) {
    dropZone.addEventListener('dragover', (e) => {
      e.preventDefault();
      dropZone.classList.add('dragging');
    });
    dropZone.addEventListener('dragleave', () => dropZone.classList.remove('dragging'));
    dropZone.addEventListener('drop', (e) => {
      e.preventDefault();
      dropZone.classList.remove('dragging');
      chooseFile(e.dataTransfer.files && e.dataTransfer.files[0]);
    });
    dropZone.addEventListener('click', (e) => {
      if (e.target.closest('button, input, a, video')) return;
      if (videoInput) videoInput.click();
    });
  }

  refreshDynamicText();
  refreshUploadTexts();

  /* ===== Activity Page ===== */
  const searchInput = document.getElementById('activitySearch');
  if (searchInput) {
    searchInput.addEventListener('input', (e) => {
      const query = e.target.value.toLowerCase();
      document.querySelectorAll('.activity-card').forEach(card => {
        const title = card.dataset.title || '';
        card.style.display = title.includes(query) ? '' : 'none';
      });
      const emptyMsg = document.getElementById('search-empty');
      if (emptyMsg) {
        const cards = [...document.querySelectorAll('.activity-card')];
        emptyMsg.hidden = cards.length === 0
          || cards.some(card => card.style.display !== 'none');
      }
    });
  }

  document.addEventListener('click', (e) => {
    const card = e.target.closest('.activity-card[data-href]');
    if (!card) return;
    if (e.target.closest('form, button, a')) return;
    window.location.href = card.dataset.href;
  });

  /* Delete confirm + rename modals */
  const confirmModal = document.getElementById('confirm-modal');
  const confirmTitle = document.getElementById('confirm-title');
  const confirmMessage = document.getElementById('confirm-message');
  const confirmOk = document.getElementById('confirm-ok');
  const renameModal = document.getElementById('rename-modal');
  const renameForm = document.getElementById('rename-form');
  const renameInput = document.getElementById('rename-input');
  const renameTitle = document.getElementById('rename-title');
  const renameSave = document.getElementById('rename-save');
  let pendingDeleteForm = null;

  document.querySelectorAll('[data-confirm-close]').forEach(el => {
    el.addEventListener('click', () => closeModal(confirmModal));
  });
  document.querySelectorAll('[data-rename-close]').forEach(el => {
    el.addEventListener('click', () => closeModal(renameModal));
  });

  if (!staticMode) {
    document.querySelectorAll('.card-actions form').forEach(form => {
      form.addEventListener('submit', (e) => {
        e.preventDefault();
        pendingDeleteForm = form;
        const name = form.dataset.name || '';
        confirmTitle.textContent = T[currentLang].deleteTitle;
        confirmMessage.textContent = T[currentLang].deleteBody.replace('{name}', name);
        confirmOk.textContent = T[currentLang].deleteOk;
        confirmOk.classList.add('modal-btn-danger');
        openModal(confirmModal, confirmOk);
      });
    });

    if (confirmOk) {
      confirmOk.addEventListener('click', () => {
        if (pendingDeleteForm) pendingDeleteForm.submit();
      });
    }

    document.querySelectorAll('.btn-rename').forEach(btn => {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        if (!renameModal) return;
        renameTitle.textContent = T[currentLang].renameTitle;
        renameSave.textContent = T[currentLang].renameSave;
        renameInput.value = btn.dataset.name;
        renameForm.action = '/rename/' + encodeURIComponent(btn.dataset.job);
        openModal(renameModal, renameInput);
        renameInput.select();
      });
    });

    if (renameForm) {
      renameForm.addEventListener('submit', (e) => {
        if (!renameInput.value.trim()) {
          e.preventDefault();
          renameInput.focus();
        }
      });
    }
  }

  window.GC = {
    staticMode,
    getLang: () => currentLang,
    setLanguage: applyLanguage,
    translateAll,
    bindLangButtons,
    bindAccountMenu,
    openModal,
    closeModal,
    showUploadError,
    clearFile,
    refreshDynamicText,
    refreshUploadTexts,
    getMovementType: () => (movementInput ? movementInput.value : 'squat_standard')
  };
});
