document.addEventListener('DOMContentLoaded', () => {
  /* ===== I18n (textContent-safe) ===== */
  const currentLang = ['en', 'id'].includes(localStorage.getItem('gc-lang'))
    ? localStorage.getItem('gc-lang') : 'id';

  function translateAll(lang) {
    document.querySelectorAll('[data-id]').forEach(el => {
      const value = el.getAttribute('data-' + lang) || el.getAttribute('data-id');
      el.textContent = value;
    });
    document.querySelectorAll('[data-ph-id]').forEach(el => {
      el.placeholder = el.getAttribute('data-ph-' + lang) || el.getAttribute('data-ph-id') || '';
    });
    document.querySelectorAll('.m-movement-badge').forEach(el => {
      const key = (el.dataset.mtype || '').trim().toLowerCase();
      if (MOVEMENT_EN[key]) el.textContent = MOVEMENT_EN[key];
    });
    document.documentElement.lang = lang;
    document.querySelectorAll('.lang-btn').forEach(b => {
      b.classList.toggle('active', b.dataset.lang === lang);
    });
  }

  translateAll(currentLang);

  document.querySelectorAll('.lang-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      localStorage.setItem('gc-lang', btn.dataset.lang);
      translateAll(btn.dataset.lang);
    });
  });

  /* ===== Movement Card Selection (Home Page) ===== */
  const movementCards = document.querySelectorAll('.movement-card');
  const movementInput = document.getElementById('selectedMovement');
  const BTN_SELECTED = 'bg-brand-green text-black';
  const BTN_IDLE = 'bg-zinc-800 text-white hover:bg-brand-green hover:text-black';

  function setSelectButton(btn, selected) {
    btn.className = `select-btn text-xs font-bold px-6 py-2 rounded-full mt-auto transition ${selected ? BTN_SELECTED : BTN_IDLE}`;
    btn.textContent = selected
      ? (btn.getAttribute('data-selected-text') || 'Selected')
      : (btn.getAttribute('data-id-text') || 'Start');
  }

  movementCards.forEach(card => {
    card.addEventListener('click', (e) => {
      if (e.target.closest('a')) return;
      movementCards.forEach(c => {
        c.classList.remove('border-brand-green');
        c.classList.add('border-zinc-800');
        const btn = c.querySelector('.select-btn');
        if (btn) setSelectButton(btn, false);
      });
      card.classList.add('border-brand-green');
      card.classList.remove('border-zinc-800');
      const activeBtn = card.querySelector('.select-btn');
      if (activeBtn) setSelectButton(activeBtn, true);
      if (movementInput) movementInput.value = card.dataset.movement;
    });
    card.addEventListener('keydown', (e) => {
      if ((e.key === 'Enter' || e.key === ' ') && e.target === card) {
        e.preventDefault();
        card.click();
      }
    });
  });

  /* ===== Upload & Analyze (AJAX + preview + progress) ===== */
  const videoInput = document.getElementById('videoInput');
  const dropZone = document.getElementById('dropZone');
  const fileNameDisplay = document.getElementById('fileNameDisplay');
  const previewContainer = document.getElementById('preview-container');
  const previewVideo = document.getElementById('preview-video');
  const uploadError = document.getElementById('upload-error');
  const progressWrapper = document.getElementById('progress-wrapper');
  const progressText = document.getElementById('progress-text');
  const progressFill = document.getElementById('progress-fill');
  const csrfMeta = document.querySelector('meta[name="csrf-token"]');

  let selectedFile = null;
  let previewUrl = null;

  function showError(msg) {
    if (!uploadError) return;
    uploadError.textContent = msg;
    uploadError.style.display = msg ? 'block' : 'none';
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

  function showPreview(file) {
    selectedFile = file;
    if (fileNameDisplay) {
      fileNameDisplay.textContent = file.name;
      fileNameDisplay.classList.add('text-brand-green');
    }
    if (!previewContainer || !previewVideo) return;
    previewUrl = URL.createObjectURL(file);
    previewVideo.src = previewUrl;
    dropZone.style.display = 'none';
    previewContainer.style.display = 'block';
  }

  function resetPreviewState() {
    if (previewUrl) { URL.revokeObjectURL(previewUrl); previewUrl = null; }
    if (previewVideo) previewVideo.src = '';
    if (previewContainer) previewContainer.style.display = 'none';
    if (dropZone) dropZone.style.display = '';
    if (videoInput) videoInput.value = '';
    if (fileNameDisplay) fileNameDisplay.classList.remove('text-brand-green');
    showError('');
    selectedFile = null;
  }

  async function analyzeFile(file) {
    if (!movementInput || !movementInput.value) {
      showError(T[currentLang].noMovement);
      return;
    }
    showError('');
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
        throw new Error(data ? (data.error || 'HTTP ' + res.status) : 'HTTP ' + res.status);
      }

      const resultJobId = data.job_id
        || (data.video_url ? data.video_url.split('/')[2] : null);
      if (!resultJobId) throw new Error(T[currentLang].noJobId);
      window.location.href = '/result/' + resultJobId;
    } catch (err) {
      showError(T[currentLang].errPrefix + err.message);
    } finally {
      clearInterval(progressTimer);
      resetProgressUI();
      if (videoInput) videoInput.value = '';
      progressWrapper.style.display = 'none';
    }
  }

  const btnConfirm = document.getElementById('btn-confirm-analyze');
  if (btnConfirm) {
    btnConfirm.addEventListener('click', () => {
      const file = selectedFile;
      resetPreviewState();
      if (file) analyzeFile(file);
    });
  }
  const btnDropzone = document.getElementById('btn-analyze-dropzone');
  if (btnDropzone) {
    btnDropzone.addEventListener('click', () => {
      if (selectedFile) analyzeFile(selectedFile);
      else if (videoInput) videoInput.click();
    });
  }
  const btnCancel = document.getElementById('btn-cancel-preview');
  if (btnCancel) btnCancel.addEventListener('click', resetPreviewState);

  if (videoInput) {
    videoInput.addEventListener('change', (e) => {
      if (e.target.files.length > 0) showPreview(e.target.files[0]);
    });
  }

  if (dropZone) {
    let dragDepth = 0;
    const validExt = /\.(mp4|mov)$/i;

    dropZone.addEventListener('dragenter', e => {
      e.preventDefault();
      dragDepth++;
      dropZone.classList.add('drag-over');
    });
    dropZone.addEventListener('dragover', e => e.preventDefault());
    dropZone.addEventListener('dragleave', e => {
      e.preventDefault();
      dragDepth = Math.max(0, dragDepth - 1);
      if (dragDepth === 0) dropZone.classList.remove('drag-over');
    });
    dropZone.addEventListener('drop', e => {
      e.preventDefault();
      dragDepth = 0;
      dropZone.classList.remove('drag-over');
      const file = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
      if (!file) return;
      if (!validExt.test(file.name)) {
        showError(T[currentLang].dropInvalid);
        return;
      }
      showPreview(file);
    });

    dropZone.addEventListener('click', (e) => {
      if (e.target.closest('button, select, input, a')) return;
      videoInput.click();
    });
    window.addEventListener('dragover', e => e.preventDefault());
    window.addEventListener('drop', e => e.preventDefault());
  }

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
        emptyMsg.hidden = [...document.querySelectorAll('.activity-card')]
          .some(card => card.style.display !== 'none');
      }
    });
  }

  document.querySelectorAll('.activity-card[data-href]').forEach(card => {
    card.addEventListener('click', (e) => {
      if (e.target.closest('form, button, a')) return;
      window.location.href = card.dataset.href;
    });
    card.addEventListener('keydown', (e) => {
      if ((e.key === 'Enter' || e.key === ' ') && e.target === card) {
        e.preventDefault();
        window.location.href = card.dataset.href;
      }
    });
  });

  /* ===== Modals (delete confirm + rename) ===== */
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

  function closeModalEl(modal) {
    if (!modal) return;
    modal.classList.remove('open');
    modal.setAttribute('aria-hidden', 'true');
    document.body.style.overflow = '';
  }

  function openModalEl(modal, focusEl) {
    if (!modal) return;
    modal.classList.add('open');
    modal.setAttribute('aria-hidden', 'false');
    document.body.style.overflow = 'hidden';
    if (focusEl) focusEl.focus();
  }

  function openConfirmModal(title, message, okLabel, danger) {
    if (!confirmModal) return;
    confirmTitle.textContent = title;
    confirmMessage.textContent = message;
    confirmOk.textContent = okLabel;
    confirmOk.classList.toggle('danger', !!danger);
    openModalEl(confirmModal, confirmOk);
  }

  document.querySelectorAll('[data-confirm-close]').forEach(el => {
    el.addEventListener('click', () => closeModalEl(confirmModal));
  });
  document.querySelectorAll('[data-rename-close]').forEach(el => {
    el.addEventListener('click', () => closeModalEl(renameModal));
  });

  document.querySelectorAll('.card-actions form').forEach(form => {
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      pendingDeleteForm = form;
      const name = form.dataset.name || '';
      openConfirmModal(
        T[currentLang].deleteTitle,
        T[currentLang].deleteBody.replace('{name}', name),
        T[currentLang].deleteOk,
        true
      );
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
      openModalEl(renameModal, renameInput);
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

  document.addEventListener('keydown', (e) => {
    if (e.key !== 'Escape') return;
    if (renameModal && renameModal.classList.contains('open')) closeModalEl(renameModal);
    else if (confirmModal && confirmModal.classList.contains('open')) closeModalEl(confirmModal);
  });
});
