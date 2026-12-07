(function () {
  "use strict";

  const API = window.GCApi;
  if (!window.__GC_API_BASE__ || !API) return;

  const state = {
    me: null,
    history: [],
    result: null,
    resultJobId: "",
    pendingDeleteJob: "",
    renameJob: "",
    mediaCache: new Map(),
    authStarted: false
  };

  const TEXT = {
    id: {
      upload: "Mengunggah video... {pct}%",
      analyzing: "Menganalisis video...",
      deleted: "Riwayat berhasil dihapus.",
      renamed: "Nama video berhasil diubah.",
      profileSaved: "Profil berhasil diperbarui.",
      resetSent: "Password berhasil diubah. Silakan masuk kembali.",
      defaultFeedback: "Gerakan sudah sangat baik. Pertahankan!",
      noHistory: "Belum ada riwayat analisis.",
      chartEmpty: "Grafik tidak tersedia",
      videoEmpty: "Video tidak tersedia",
      deleteTitle: "Hapus aktivitas?",
      deleteBody: 'Hapus "{name}"? Tindakan ini tidak bisa dibatalkan.',
      deleteOk: "Hapus",
      renameTitle: "Ganti Nama File",
      save: "Simpan",
      qualityScore: "Skor Kualitas",
      notScored: "Tidak dinilai",
      duration: "Durasi",
      holdDuration: "Durasi Tahan",
      target: "Target",
      cycles: "Siklus",
      sequence: "Rangkaian",
      status: "Status",
      pairs: "Pasangan",
      perSide: "Per Sisi",
      leftRev: "Putaran Kiri",
      rightRev: "Putaran Kanan",
      method: "Metode",
      methodValue: "estimasi sementara (sudut 2D)",
      repetitions: "Repetisi",
      rom: "Rentang Gerak",
      consistency: "Konsistensi",
      stability: "Stabilitas",
      movementControl: "Kontrol Gerakan",
      detected: "terdeteksi",
      incomplete: "belum lengkap",
      uncalibrated: "belum terkalibrasi",
      positionsMissing: "posisi tidak dideteksi",
      targetMissing: "target belum ditetapkan",
      notAvailable: "N/A"
    },
    en: {
      upload: "Uploading video... {pct}%",
      analyzing: "Analyzing video...",
      deleted: "History deleted.",
      renamed: "Video name updated.",
      profileSaved: "Profile updated.",
      resetSent: "Password changed. Please sign in again.",
      defaultFeedback: "Excellent movement. Keep it up!",
      noHistory: "No analysis history yet.",
      chartEmpty: "Chart not available",
      videoEmpty: "Video not available",
      deleteTitle: "Delete activity?",
      deleteBody: 'Delete "{name}"? This cannot be undone.',
      deleteOk: "Delete",
      renameTitle: "Rename File",
      save: "Save",
      qualityScore: "Quality Score",
      notScored: "Not scored",
      duration: "Duration",
      holdDuration: "Hold Duration",
      target: "Target",
      cycles: "Cycles",
      sequence: "Sequence",
      status: "Status",
      pairs: "Pairs",
      perSide: "Per Side",
      leftRev: "Left Revolutions",
      rightRev: "Right Revolutions",
      method: "Method",
      methodValue: "temporary estimate (2D angle)",
      repetitions: "Repetitions",
      rom: "Range of Motion",
      consistency: "Consistency",
      stability: "Stability",
      movementControl: "Movement Control",
      detected: "detected",
      incomplete: "incomplete",
      uncalibrated: "not calibrated",
      positionsMissing: "positions not detected",
      targetMissing: "target not set",
      notAvailable: "N/A"
    }
  };

  const ERRORS = {
    id: {
      bad_credentials: "Username atau password salah.",
      missing_fields: "Field wajib belum lengkap.",
      password_short: "Password minimal 4 karakter.",
      password_mismatch: "Konfirmasi password tidak cocok.",
      username_taken: "Username sudah dipakai.",
      email_taken: "Email sudah dipakai.",
      email_not_found: "Email tidak ditemukan.",
      reset_expired: "Link reset sudah kedaluwarsa.",
      reset_invalid: "Link reset tidak valid.",
      bad_old_password: "Password lama salah.",
      no_video: "Tidak ada video yang diunggah.",
      bad_format: "Format file tidak didukung.",
      bad_movement: "Gerakan tidak dikenal.",
      too_large: "Ukuran file melebihi batas.",
      quota_exceeded: "Kuota video tercapai.",
      pipeline_error: "Analisis gagal diproses.",
      storage_error: "Gagal menyimpan hasil.",
      server_error: "Terjadi kesalahan server.",
      not_found: "Data tidak ditemukan.",
      auth_required: "Silakan masuk terlebih dahulu.",
      token_invalid: "Sesi tidak valid. Silakan masuk kembali.",
      token_expired: "Sesi kedaluwarsa. Silakan masuk kembali.",
      user_not_found: "User tidak ditemukan.",
      network_error: "Gagal terhubung ke server.",
      upstream_timeout: "Server terlalu lama merespons.",
      upstream_error: "Gagal menghubungi server analisis.",
      config_error: "Konfigurasi server belum lengkap."
    },
    en: {
      bad_credentials: "Wrong username or password.",
      missing_fields: "Required fields are missing.",
      password_short: "Password must be at least 4 characters.",
      password_mismatch: "Password confirmation does not match.",
      username_taken: "Username is already taken.",
      email_taken: "Email is already taken.",
      email_not_found: "Email not found.",
      reset_expired: "The reset link has expired.",
      reset_invalid: "The reset link is invalid.",
      bad_old_password: "Current password is wrong.",
      no_video: "No video was uploaded.",
      bad_format: "Unsupported file format.",
      bad_movement: "Unknown movement.",
      too_large: "File size exceeds the limit.",
      quota_exceeded: "Video quota reached.",
      pipeline_error: "Analysis failed to process.",
      storage_error: "Failed to save the result.",
      server_error: "A server error occurred.",
      not_found: "Data not found.",
      auth_required: "Please sign in first.",
      token_invalid: "Invalid session. Please sign in again.",
      token_expired: "Session expired. Please sign in again.",
      user_not_found: "User not found.",
      network_error: "Could not reach the server.",
      upstream_timeout: "The server took too long to respond.",
      upstream_error: "Could not reach the analysis server.",
      config_error: "Server configuration is incomplete."
    }
  };

  function lang() {
    if (window.GC && typeof window.GC.getLang === "function") {
      return window.GC.getLang();
    }
    return localStorage.getItem("gc-lang") === "en" ? "en" : "id";
  }

  function pick(id, en) {
    return lang() === "en" ? en : id;
  }

  function esc(value) {
    return String(value === null || value === undefined ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function movementLabel(item) {
    const key = ((item && item.movement_type) || "").trim().toLowerCase();
    if (lang() === "en" && typeof MOVEMENT_EN !== "undefined" && MOVEMENT_EN[key]) {
      return MOVEMENT_EN[key];
    }
    return (item && item.movement_label) || "";
  }

  function num(value, digits) {
    if (value === null || value === undefined || value === "") {
      return pick("N/A", "N/A");
    }
    const parsed = Number(value);
    if (Number.isNaN(parsed)) return pick("N/A", "N/A");
    return typeof digits === "number" ? parsed.toFixed(digits) : String(parsed);
  }

  function errorText(error) {
    const key = error && error.key;
    const table = ERRORS[lang()] || ERRORS.id;
    if (key && table[key]) return table[key];
    if (error && error.message) return error.message;
    return pick("Terjadi kesalahan.", "Something went wrong.");
  }

  function $(selector, root) {
    return (root || document).querySelector(selector);
  }

  function showFlash(message, category) {
    const root = $("[data-flash-root]");
    if (!root) return;
    const node = document.createElement("div");
    node.className = "flash " + (category || "success");
    node.textContent = message;
    root.appendChild(node);
    window.setTimeout(function () {
      node.remove();
    }, 6000);
  }

  function showBox(node, message) {
    if (!node) return;
    node.textContent = message || "";
    node.hidden = !message;
  }

  function setBusy(node, busy) {
    if (!node) return;
    node.disabled = Boolean(busy);
  }

  function pageName() {
    return document.body.dataset.page || "";
  }

  function isProtectedPage() {
    return pageName() === "history"
      || pageName() === "profile"
      || pageName() === "result_detail";
  }

  const navHost = $(".nav-account");
  const guestNavHTML = navHost ? navHost.innerHTML : "";
  const authTemplate = document.getElementById("auth-nav-template");

  function bindLogoutForms() {
    document.querySelectorAll("form[data-logout-form]").forEach(function (form) {
      if (form.dataset.gcLogoutBound === "1") return;
      form.dataset.gcLogoutBound = "1";
      form.addEventListener("submit", function (event) {
        event.preventDefault();
        API.logout();
        window.location.assign("/");
      });
    });
  }

  function refreshNavBindings() {
    if (window.GC) {
      if (typeof window.GC.translateAll === "function") {
        window.GC.translateAll(window.GC.getLang());
      }
      if (typeof window.GC.bindLangButtons === "function") window.GC.bindLangButtons();
      if (typeof window.GC.bindAccountMenu === "function") window.GC.bindAccountMenu();
    }
    bindLogoutForms();
  }

  function renderGuestNav() {
    if (!navHost) return;
    navHost.innerHTML = guestNavHTML;
    refreshNavBindings();
  }

  function renderAuthNav(user) {
    if (!navHost || !authTemplate) return;
    navHost.innerHTML = "";
    navHost.appendChild(authTemplate.content.cloneNode(true));
    const username = $("[data-auth-username]", navHost);
    if (username) username.textContent = (user && user.username) || "";
    const used = $("[data-auth-videos-used]", navHost);
    const max = $("[data-auth-videos-max]", navHost);
    if (used) used.textContent = String((user && user.videos_used) || 0);
    if (max) max.textContent = String((user && user.videos_max) || 0);
    const quota = $("[data-auth-quota]", navHost);
    if (quota) {
      quota.setAttribute(
        "aria-label",
        pick("Video tersimpan: ", "Saved videos: ")
          + String((user && user.videos_used) || 0) + "/"
          + String((user && user.videos_max) || 0)
      );
    }
    const profileLink = $("[data-auth-profile-link]", navHost);
    if (profileLink) profileLink.classList.toggle("active", pageName() === "profile");
    refreshNavBindings();
  }

  async function refreshAuth() {
    if (!API.hasToken()) {
      state.me = null;
      renderGuestNav();
      return;
    }
    try {
      state.me = await API.me();
      renderAuthNav(state.me);
    } catch (error) {
      if (error.status !== 401) renderGuestNav();
    }
  }

  async function initAuth() {
    if (state.authStarted) return;
    state.authStarted = true;
    if (API.hasToken()) {
      await refreshAuth();
      return;
    }
    renderGuestNav();
    if (isProtectedPage()) window.location.assign("/login");
  }

  function authErrorNode() {
    return $("[data-auth-error]");
  }

  function bindLogin() {
    const form = $('[data-auth-form="login"]');
    if (!form) return;
    form.addEventListener("submit", async function (event) {
      event.preventDefault();
      const username = (form.elements.namedItem("username").value || "").trim();
      const password = form.elements.namedItem("password").value || "";
      const errorNode = authErrorNode();
      const button = form.querySelector('button[type="submit"]');
      showBox(errorNode, "");
      setBusy(button, true);
      try {
        await API.login({ username: username, password: password });
        const next = new URLSearchParams(window.location.search).get("next");
        const safeNext = next && next.startsWith("/") && !next.startsWith("//")
          ? next : "/";
        window.location.assign(safeNext);
      } catch (error) {
        showBox(errorNode, errorText(error));
      } finally {
        setBusy(button, false);
      }
    });
  }

  function bindRegister() {
    const form = $('[data-auth-form="register"]');
    if (!form) return;
    form.addEventListener("submit", async function (event) {
      event.preventDefault();
      const username = (form.elements.namedItem("username").value || "").trim();
      const email = (form.elements.namedItem("email").value || "").trim();
      const password = form.elements.namedItem("password").value || "";
      const errorNode = authErrorNode();
      const button = form.querySelector('button[type="submit"]');
      showBox(errorNode, "");
      setBusy(button, true);
      try {
        await API.register({ username: username, email: email, password: password });
        await API.login({ username: username, password: password });
        window.location.assign("/");
      } catch (error) {
        showBox(errorNode, errorText(error));
      } finally {
        setBusy(button, false);
      }
    });
  }

  function bindForgotPassword() {
    const form = $('[data-auth-form="forgot"]');
    if (!form) return;
    form.addEventListener("submit", async function (event) {
      event.preventDefault();
      const email = (form.elements.namedItem("email").value || "").trim();
      const errorNode = authErrorNode();
      const successNode = $("[data-auth-success]");
      const button = form.querySelector('button[type="submit"]');
      showBox(errorNode, "");
      showBox(successNode, "");
      setBusy(button, true);
      try {
        const data = await API.forgotPassword(email);
        const params = new URLSearchParams({
          token: (data && data.token) || "",
          username: (data && data.username) || "",
          email: (data && data.email) || email
        });
        window.location.assign("/reset-password?" + params.toString());
      } catch (error) {
        showBox(errorNode, errorText(error));
      } finally {
        setBusy(button, false);
      }
    });
  }

  function bindResetPassword() {
    const form = $('[data-auth-form="reset"]');
    if (!form) return;
    const params = new URLSearchParams(window.location.search);
    const tokenInput = $("[data-reset-token]", form);
    if (tokenInput && params.get("token")) tokenInput.value = params.get("token");
    const username = $("[data-reset-username]");
    const email = $("[data-reset-email]");
    if (username && params.get("username")) username.textContent = params.get("username");
    if (email && params.get("email")) email.textContent = params.get("email");

    form.addEventListener("submit", async function (event) {
      event.preventDefault();
      const token = tokenInput ? tokenInput.value.trim() : "";
      const newPassword = form.elements.namedItem("new_password").value || "";
      const confirmPassword = form.elements.namedItem("confirm_password").value || "";
      const errorNode = authErrorNode();
      const button = form.querySelector('button[type="submit"]');
      showBox(errorNode, "");
      setBusy(button, true);
      try {
        await API.resetPassword({
          token: token,
          new_password: newPassword,
          confirm_password: confirmPassword
        });
        showFlash(pick(TEXT.id.resetSent, TEXT.en.resetSent), "success");
        window.setTimeout(function () { window.location.assign("/login?reset=1"); }, 900);
      } catch (error) {
        showBox(errorNode, errorText(error));
      } finally {
        setBusy(button, false);
      }
    });
  }

  function fillProfile(user) {
    const data = user || {};
    const name = (data.first_name || data.full_name || data.username || "?").trim();
    const avatar = $("[data-profile-avatar]");
    const heading = $("[data-profile-name]");
    const subtitle = $("[data-profile-subtitle]");
    if (avatar) avatar.textContent = (name.charAt(0) || "?").toUpperCase();
    if (heading) {
      heading.textContent = ((data.first_name || data.full_name || data.username || "") + " "
        + (data.last_name || "")).trim();
    }
    if (subtitle) subtitle.textContent = data.job_title || data.email || "Fitness Education";
    ["first_name", "last_name", "job_title", "email"].forEach(function (nameKey) {
      const input = document.getElementById(nameKey);
      if (input) input.value = data[nameKey] || "";
    });
  }

  function bindProfile() {
    const form = $("[data-profile-form]");
    if (!form) return;
    const errorNode = $("[data-profile-error]");
    form.addEventListener("submit", async function (event) {
      event.preventDefault();
      const button = form.querySelector('button[type="submit"]');
      showBox(errorNode, "");
      setBusy(button, true);
      try {
        const payload = {
          first_name: (form.elements.namedItem("first_name").value || "").trim(),
          last_name: (form.elements.namedItem("last_name").value || "").trim(),
          job_title: (form.elements.namedItem("job_title").value || "").trim(),
          email: (form.elements.namedItem("email").value || "").trim(),
          old_password: form.elements.namedItem("old_password").value || "",
          new_password: form.elements.namedItem("new_password").value || ""
        };
        const data = await API.updateProfile(payload);
        state.me = data;
        fillProfile(data);
        renderAuthNav(data);
        const oldPassword = form.elements.namedItem("old_password");
        const newPassword = form.elements.namedItem("new_password");
        if (oldPassword) oldPassword.value = "";
        if (newPassword) newPassword.value = "";
        showFlash(pick(TEXT.id.profileSaved, TEXT.en.profileSaved), "success");
      } catch (error) {
        showBox(errorNode, errorText(error));
      } finally {
        setBusy(button, false);
      }
    });
  }

  async function initProfile() {
    if (!API.hasToken()) return;
    try {
      state.me = await API.me();
      fillProfile(state.me);
    } catch (error) {
      if (error.status !== 401) showFlash(errorText(error), "error");
    }
    bindProfile();
  }

  function uploadText() {
    return pick(TEXT.id.upload, TEXT.en.upload);
  }

  async function analyzeFile(file) {
    const wrapper = $("#progress-wrapper");
    const text = $("#progress-text");
    const fill = $("#progress-fill");
    const movementInput = $("#selectedMovement");
    const movement = movementInput && movementInput.value
      ? movementInput.value
      : "squat_standard";
    if (wrapper) {
      wrapper.style.display = "block";
      wrapper.scrollIntoView({ behavior: "smooth", block: "center" });
    }
    if (fill) {
      fill.classList.remove("indeterminate");
      fill.style.width = "0%";
    }
    if (text) text.textContent = uploadText().replace("{pct}", "0");
    try {
      const data = await API.analyzeVideo(file, movement, {
        onUploadProgress: function (loaded, total) {
          if (!total) return;
          const percent = Math.min(100, Math.round((loaded / total) * 100));
          if (fill) fill.style.width = percent + "%";
          if (text) text.textContent = uploadText().replace("{pct}", String(percent));
        },
        onUploadComplete: function () {
          if (fill) {
            fill.classList.add("indeterminate");
            fill.style.width = "";
          }
          if (text) text.textContent = pick(TEXT.id.analyzing, TEXT.en.analyzing);
        }
      });
      if (!data || !data.job_id) {
        const error = new Error(pick("ID hasil tidak ditemukan.", "Result ID not found."));
        error.key = "server_error";
        throw error;
      }
      window.location.assign("/result?job_id=" + encodeURIComponent(data.job_id));
    } catch (error) {
      if (error.status === 401) return;
      if (window.GC && typeof window.GC.showUploadError === "function") {
        window.GC.showUploadError(errorText(error));
      }
    } finally {
      if (wrapper) wrapper.style.display = "none";
      if (fill) {
        fill.classList.add("indeterminate");
        fill.style.width = "";
      }
    }
  }

  window.GCStatic = { analyzeFile: analyzeFile };

  function metricTile(id, en, value) {
    return '<div class="mini-metric">'
      + '<span class="mini-label">' + esc(pick(id, en)) + "</span>"
      + '<span class="mini-value">' + value + "</span>"
      + "</div>";
  }

  function activityMetrics(item, mkind, isStatic) {
    const metric = item.metric || {};
    let html = "";
    if (mkind === "hold") {
      html += metricTile(
        "Durasi", "Duration",
        metric.hold_sec !== null && metric.hold_sec !== undefined
          ? esc(num(metric.hold_sec, 1)) + "s"
          : "N/A"
      );
      html += metricTile(
        "Siklus", "Cycles",
        metric.cycles !== null && metric.cycles !== undefined ? esc(metric.cycles) : "N/A"
      );
    } else if (mkind === "sequence") {
      const positions = Array.isArray(metric.positions) && metric.positions.length
        ? metric.positions.join("\u2192")
        : pick("belum terkalibrasi", "uncalibrated");
      html += metricTile("Rangkaian", "Sequence", esc(positions));
    } else if (mkind === "pairs") {
      html += metricTile(
        "Pasangan", "Pairs",
        metric.pairs !== null && metric.pairs !== undefined ? esc(metric.pairs) : "N/A"
      );
      html += metricTile(
        "Per Sisi", "Per Side",
        esc(metric.reps_left) + " / " + esc(metric.reps_right)
      );
    } else if (mkind === "revolutions") {
      html += metricTile("Putaran Kiri", "Left Rev.", esc(metric.revolutions_left));
      html += metricTile("Putaran Kanan", "Right Rev.", esc(metric.revolutions_right));
    } else {
      let reps;
      if (isStatic) {
        reps = item.duration_sec !== null && item.duration_sec !== undefined
          ? esc(num(item.duration_sec, 1)) + "s"
          : "N/A";
      } else {
        reps = item.reps !== null && item.reps !== undefined ? esc(item.reps) : "N/A";
      }
      html += metricTile("Repetisi", "Repetition", reps);
    }
    html += metricTile(
      "Rentang Gerak", "Range of Motion",
      item.rom !== null && item.rom !== undefined
        ? esc(num(item.rom, 1)) + "\u00b0"
        : "N/A"
    );
    let consistencyClass = "";
    if (item.consistency === null || item.consistency === undefined) {
      consistencyClass = "text-muted";
    } else if (Number(item.consistency) >= 0.8) {
      consistencyClass = "text-primary";
    }
    html += metricTile(
      "Konsistensi", "Consistency",
      '<span class="' + consistencyClass + '">'
        + (item.consistency !== null && item.consistency !== undefined
          ? esc(num(Number(item.consistency) * 100, 1)) + "%"
          : "N/A")
        + "</span>"
    );
    html += metricTile(
      "Stabilitas", "Stability",
      '<span class="' + (item.stability === null || item.stability === undefined ? "text-muted" : "") + '">'
        + (item.stability !== null && item.stability !== undefined
          ? esc(String(Math.trunc(Number(item.stability)))) + "%"
          : "N/A")
        + "</span>"
    );
    return html;
  }

  function activityCardHTML(item) {
    const jobId = item.job_id || "";
    const videoName = item.original_name || "";
    const movementLabelText = movementLabel(item);
    const dateLabel = lang() === "en"
      ? (item.timestamp_label_en || item.timestamp_label || "")
      : (item.timestamp_label || "");
    const title = (videoName + " " + movementLabelText + " " + dateLabel).toLowerCase();
    const scoreClass = item.score_label === "Baik"
      ? "good" : (item.score_label === "Cukup" ? "fair" : "bad");
    const isStatic = item.exercise_type === "static" || item.movement_type === "vsit_hold";
    const mkind = item.metric ? (item.metric_kind || "") : "";
    const unscored = mkind === "hold" || mkind === "sequence";
    const scoreLabel = lang() === "en"
      ? (item.score_label_en || item.score_label || "")
      : (item.score_label || "");
    const scoreHtml = unscored
      ? '<span class="score-value is-muted">\u2014</span>'
        + '<span class="score-tag is-muted">' + esc(pick("Tidak dinilai", "Not scored")) + "</span>"
      : '<span class="score-value score-' + scoreClass + '">'
        + esc(num(item.score, 1)) + "%</span>"
        + '<span class="score-tag score-tag-' + scoreClass + '">' + esc(scoreLabel) + "</span>";
    const chartHtml = item.angle_series
      ? '<canvas class="activity-chart" data-series="'
        + esc(JSON.stringify(item.angle_series)) + '"></canvas>'
      : '<p class="chart-empty">' + esc(pick(TEXT.id.chartEmpty, TEXT.en.chartEmpty)) + "</p>";
    const renameLabel = pick("Ganti nama", "Rename");
    const deleteLabel = pick("Hapus", "Delete");
    const resultHref = "/result?job_id=" + encodeURIComponent(jobId);
    return '<div class="activity-card" data-href="' + esc(resultHref)
      + '" data-title="' + esc(title) + '">'
      + '<div class="activity-left">'
      + '<span class="activity-mtype m-movement-badge" data-mtype="'
      + esc(item.movement_type || "") + '" data-gc-id-label="'
      + esc(item.movement_label || "") + '">' + esc(movementLabelText) + "</span>"
      + '<div class="score-block">'
      + '<span class="metric-label">' + esc(pick(TEXT.id.qualityScore, TEXT.en.qualityScore)) + "</span>"
      + scoreHtml
      + "</div>"
      + '<div class="mini-metrics">' + activityMetrics(item, mkind, isStatic) + "</div>"
      + "</div>"
      + '<div class="activity-right">'
      + '<div class="activity-card-head">'
      + '<a class="activity-name" href="' + esc(resultHref) + '">' + esc(videoName) + "</a>"
      + '<span class="activity-date">' + esc(dateLabel) + "</span>"
      + "</div>"
      + '<div class="chart-box">' + chartHtml + "</div>"
      + "</div>"
      + '<div class="card-actions">'
      + '<button type="button" class="btn-icon-sm btn-rename" data-job="' + esc(jobId)
      + '" data-name="' + esc(videoName) + '" aria-label="' + esc(renameLabel) + '">'
      + '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z"/></svg>'
      + "</button>"
      + '<form method="post" action="/api/delete/' + esc(jobId)
      + '" data-delete-job="' + esc(jobId) + '" data-name="' + esc(videoName) + '">'
      + '<button type="submit" class="btn-icon-sm" aria-label="' + esc(deleteLabel) + '">'
      + '<svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/><line x1="10" x2="10" y1="11" y2="17"/><line x1="14" x2="14" y1="11" y2="17"/></svg>'
      + "</button></form></div></div>";
  }

  function destroyCharts(root) {
    if (window.GCCharts && typeof window.GCCharts.destroyWithin === "function") {
      window.GCCharts.destroyWithin(root);
    }
  }

  function renderHistory() {
    const list = $("#activityList");
    const empty = $("#activity-empty");
    if (!list || !empty) return;
    destroyCharts(list);
    if (!state.history.length) {
      list.innerHTML = "";
      list.hidden = true;
      empty.hidden = false;
      empty.textContent = pick(TEXT.id.noHistory, TEXT.en.noHistory);
      return;
    }
    list.hidden = false;
    empty.hidden = true;
    list.innerHTML = state.history.map(activityCardHTML).join("");
    if (window.GCCharts && typeof window.GCCharts.renderActivityCharts === "function") {
      window.GCCharts.renderActivityCharts(list);
    }
  }

  async function initHistory() {
    if (!API.hasToken()) return;
    try {
      const data = await API.history();
      state.history = Array.isArray(data.items) ? data.items : [];
      renderHistory();
    } catch (error) {
      if (error.status === 401) return;
      const list = $("#activityList");
      const empty = $("#activity-empty");
      if (list) list.hidden = true;
      if (empty) {
        empty.hidden = false;
        empty.textContent = errorText(error);
      }
    }
  }

  function initHistoryActions() {
    const confirmModal = $("#confirm-modal");
    const confirmTitle = $("#confirm-title");
    const confirmMessage = $("#confirm-message");
    const confirmOk = $("#confirm-ok");
    const renameModal = $("#rename-modal");
    const renameTitle = $("#rename-title");
    const renameInput = $("#rename-input");
    const renameSave = $("#rename-save");
    const renameForm = $("#rename-form");

    if (confirmOk && confirmOk.dataset.gcBound !== "1") {
      confirmOk.dataset.gcBound = "1";
      confirmOk.addEventListener("click", async function () {
        const jobId = state.pendingDeleteJob;
        if (!jobId) return;
        setBusy(confirmOk, true);
        try {
          await API.deleteAnalysis(jobId);
          state.pendingDeleteJob = "";
          if (window.GC) window.GC.closeModal(confirmModal);
          const data = await API.history();
          state.history = Array.isArray(data.items) ? data.items : [];
          renderHistory();
          await refreshAuth();
          showFlash(pick(TEXT.id.deleted, TEXT.en.deleted), "success");
        } catch (error) {
          if (error.status !== 401) showFlash(errorText(error), "error");
        } finally {
          setBusy(confirmOk, false);
        }
      });
    }

    document.addEventListener("submit", function (event) {
      const form = event.target.closest("form[data-delete-job]");
      if (!form) return;
      event.preventDefault();
      state.pendingDeleteJob = form.dataset.deleteJob || "";
      if (confirmTitle) confirmTitle.textContent = pick(TEXT.id.deleteTitle, TEXT.en.deleteTitle);
      if (confirmMessage) {
        confirmMessage.textContent = pick(TEXT.id.deleteBody, TEXT.en.deleteBody)
          .replace("{name}", form.dataset.name || "");
      }
      if (confirmOk) confirmOk.textContent = pick(TEXT.id.deleteOk, TEXT.en.deleteOk);
      if (window.GC) window.GC.openModal(confirmModal, confirmOk);
    });

    document.addEventListener("click", function (event) {
      const button = event.target.closest(".btn-rename[data-job]");
      if (!button) return;
      event.preventDefault();
      state.renameJob = button.dataset.job || "";
      if (renameTitle) renameTitle.textContent = pick(TEXT.id.renameTitle, TEXT.en.renameTitle);
      if (renameSave) renameSave.textContent = pick(TEXT.id.save, TEXT.en.save);
      if (renameInput) {
        renameInput.value = button.dataset.name || "";
        if (window.GC) window.GC.openModal(renameModal, renameInput);
        renameInput.select();
      }
    });

    if (renameForm && renameForm.dataset.gcBound !== "1") {
      renameForm.dataset.gcBound = "1";
      renameForm.addEventListener("submit", async function (event) {
        event.preventDefault();
        const name = renameInput ? renameInput.value.trim() : "";
        if (!name || !state.renameJob) {
          if (renameInput) renameInput.focus();
          return;
        }
        try {
          await API.rename(state.renameJob, name);
          state.renameJob = "";
          if (window.GC) window.GC.closeModal(renameModal);
          const data = await API.history();
          state.history = Array.isArray(data.items) ? data.items : [];
          renderHistory();
          showFlash(pick(TEXT.id.renamed, TEXT.en.renamed), "success");
        } catch (error) {
          if (error.status !== 401) showFlash(errorText(error), "error");
        }
      });
    }
  }

  function metricTileLarge(id, en, value) {
    return '<div class="metric-tile">'
      + '<span class="tile-label">' + esc(pick(id, en)) + "</span>"
      + '<span class="tile-value">' + value + "</span>"
      + "</div>";
  }

  function resultMetrics(data, mkind, isStatic) {
    const metric = data.metric || {};
    let html = "";
    if (mkind === "hold") {
      html += metricTileLarge(
        "Durasi Tahan", "Hold Duration",
        metric.hold_sec !== null && metric.hold_sec !== undefined
          ? esc(num(metric.hold_sec, 1)) + "s"
          : "N/A"
      );
      html += metricTileLarge(
        "Target", "Target",
        metric.target_sec
          ? esc(num(metric.target_sec, 0)) + "s"
          : esc(pick(TEXT.id.targetMissing, TEXT.en.targetMissing))
      );
      html += metricTileLarge(
        "Siklus", "Cycles",
        metric.cycles !== null && metric.cycles !== undefined ? esc(metric.cycles) : "N/A"
      );
    } else if (mkind === "sequence") {
      const positions = Array.isArray(metric.positions) && metric.positions.length
        ? metric.positions.join(" \u2192 ")
        : pick(TEXT.id.positionsMissing, TEXT.en.positionsMissing);
      html += metricTileLarge("Rangkaian", "Sequence", esc(positions));
      let statusText;
      if (metric.sequence_complete === true) statusText = pick(TEXT.id.detected, TEXT.en.detected);
      else if (metric.sequence_complete === false) statusText = pick(TEXT.id.incomplete, TEXT.en.incomplete);
      else statusText = pick(TEXT.id.uncalibrated, TEXT.en.uncalibrated);
      html += metricTileLarge("Status", "Status", esc(statusText));
    } else if (mkind === "pairs") {
      html += metricTileLarge(
        "Pasangan", "Pairs",
        metric.pairs !== null && metric.pairs !== undefined ? esc(metric.pairs) : "N/A"
      );
      html += metricTileLarge(
        "Per Sisi", "Per Side",
        esc(metric.reps_left) + " / " + esc(metric.reps_right)
      );
    } else if (mkind === "revolutions") {
      html += metricTileLarge("Putaran Kiri", "Left Revolutions", esc(metric.revolutions_left));
      html += metricTileLarge("Putaran Kanan", "Right Revolutions", esc(metric.revolutions_right));
      html += metricTileLarge(
        "Metode", "Method",
        esc(pick(TEXT.id.methodValue, TEXT.en.methodValue))
      );
    } else if (isStatic) {
      html += metricTileLarge(
        "Durasi Tahan", "Hold Duration",
        data.duration_sec !== null && data.duration_sec !== undefined
          ? esc(num(data.duration_sec, 1)) + "s"
          : "N/A"
      );
    } else {
      html += metricTileLarge(
        "Repetisi", "Repetitions",
        data.reps !== null && data.reps !== undefined ? esc(data.reps) : "N/A"
      );
    }
    html += metricTileLarge(
      "Rentang Gerak", "Range of Motion",
      data.rom !== null && data.rom !== undefined
        ? esc(num(data.rom, 1)) + "\u00b0"
        : "N/A"
    );
    html += metricTileLarge(
      "Stabilitas", "Stability",
      data.stability !== null && data.stability !== undefined
        ? esc(String(Math.trunc(Number(data.stability)))) + "%"
        : "N/A"
    );
    if (!isStatic && mkind !== "hold" && mkind !== "sequence") {
      html += metricTileLarge(
        "Konsistensi", "Consistency",
        data.consistency !== null && data.consistency !== undefined
          ? esc(num(Number(data.consistency) * 100, 1)) + "%"
          : "N/A"
      );
    }
    if (data.movement_control !== null && data.movement_control !== undefined) {
      html += metricTileLarge(
        "Kontrol Gerakan", "Movement Control",
        esc(String(Math.trunc(Number(data.movement_control)))) + "%"
      );
    }
    return html;
  }

  function downloadButton(url, name, id, en) {
    if (!url) return "";
    if (API.isRelativePath(url)) {
      return '<a class="btn btn-selected btn-sm" href="#" data-protected-download="'
        + esc(url) + '" data-download-name="' + esc(name || "") + '">'
        + esc(pick(id, en)) + "</a>";
    }
    return '<a class="btn btn-selected btn-sm" href="' + esc(url)
      + '" download="' + esc(name || "") + '">' + esc(pick(id, en)) + "</a>";
  }

  function videoButton(url, name, id, en) {
    if (!url) return "";
    if (API.isRelativePath(url)) {
      return '<a class="btn btn-fitness btn-sm" href="#" data-protected-download="'
        + esc(url) + '" data-download-name="' + esc(name || "") + '">'
        + esc(pick(id, en)) + "</a>";
    }
    return '<a class="btn btn-fitness btn-sm" href="' + esc(url)
      + '" download="' + esc(name || "") + '">' + esc(pick(id, en)) + "</a>";
  }

  function resultHTML(data) {
    const files = data.files || {};
    const jobId = data.job_id || "";
    const scoreClass = data.score_label === "Baik"
      ? "good" : (data.score_label === "Cukup" ? "fair" : "bad");
    const scoreValue = data.score !== null && data.score !== undefined ? Number(data.score) : 0;
    const isStatic = data.exercise_type === "static" || data.movement_type === "vsit_hold";
    const mkind = data.metric ? (data.metric_kind || "") : "";
    const unscored = mkind === "hold" || mkind === "sequence";
    const scoreLabel = lang() === "en"
      ? (data.score_label_en || data.score_label || "")
      : (data.score_label || "");
    const timestamp = lang() === "en"
      ? (data.timestamp_label_en || data.timestamp_label || "")
      : (data.timestamp_label || "");
    const videoUrl = data.video_url || (files.video
      ? "/api/download/" + encodeURIComponent(jobId) + "/" + encodeURIComponent(files.video)
      : "");
    const plotUrl = data.plot_url || (files.plot
      ? "/api/download/" + encodeURIComponent(jobId) + "/" + encodeURIComponent(files.plot)
      : "");
    const csvUrl = data.csv_url || (files.csv
      ? "/api/download/" + encodeURIComponent(jobId) + "/" + encodeURIComponent(files.csv)
      : "");
    const videoSource = videoUrl
      ? (API.isRelativePath(videoUrl)
        ? ' data-media-src="' + esc(videoUrl) + '"'
        : ' src="' + esc(videoUrl) + '"')
      : "";
    const plotSource = plotUrl
      ? (API.isRelativePath(plotUrl)
        ? ' data-media-src="' + esc(plotUrl) + '"'
        : ' src="' + esc(plotUrl) + '"')
      : "";
    const scorePanel = unscored
      ? '<div class="gc-card score-panel"><div class="score-panel-head">'
        + '<span class="panel-pill">' + esc(pick("Penilaian", "Assessment")) + "</span>"
        + '<div class="score-main"><span class="score-tag">'
        + esc(pick(TEXT.id.notScored, TEXT.en.notScored)) + "</span></div></div>"
        + '<p class="score-note">'
        + esc(pick("Metrik ini dilaporkan tanpa skor numerik.", "This metric is reported without a numeric score."))
        + "</p></div>"
      : '<div class="gc-card score-panel"><div class="score-panel-head">'
        + '<span class="panel-pill">' + esc(pick(TEXT.id.qualityScore, TEXT.en.qualityScore)) + "</span>"
        + '<div class="score-main"><span class="score-big score-' + scoreClass + '">'
        + esc(num(scoreValue, 1)) + "%"
        + (scoreClass === "bad"
          ? ' <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m21 16-9 5-9-5"/><path d="m3 8 9-5 9 5"/><path d="M12 22V3"/></svg>'
          : "")
        + "</span><span class=\"score-tag score-tag-" + scoreClass + "\">"
        + esc(scoreLabel) + "</span></div></div>"
        + '<div class="score-bar"><span class="score-bar-fill fill-' + scoreClass
        + '" style="width: ' + esc(num(Math.min(100, Math.max(0, scoreValue)), 1))
        + '%;"></span></div></div>';
    const feedbackList = lang() === "en"
      ? (Array.isArray(data.feedbacks_en) && data.feedbacks_en.length
        ? data.feedbacks_en : (data.feedbacks || []))
      : (data.feedbacks || []);
    const feedbacks = feedbackList.length
      ? feedbackList.map(function (item) { return "<li>" + esc(item) + "</li>"; }).join("")
      : "<li>" + esc(pick(TEXT.id.defaultFeedback, TEXT.en.defaultFeedback)) + "</li>";
    const chartBlock = data.angle_data
      ? '<div class="gc-card detail-block"><span class="panel-pill">'
        + esc(pick("Grafik Sudut", "Angle Graph"))
        + '</span><div class="chart-wrap detail-chart"><canvas id="angleChart"></canvas></div></div>'
      : (plotUrl
        ? '<div class="gc-card detail-block"><span class="panel-pill">'
          + esc(pick("Grafik Sudut", "Angle Graph"))
          + '</span><img class="plot-img" alt="Plot sudut sendi"' + plotSource + "></div>"
        : "");
    return '<div class="detail-grid">'
      + '<div class="gc-card video-card">'
      + '<span class="panel-pill">' + esc(pick("Video Dianalisis", "Analyzed Video")) + "</span>"
      + (videoUrl
        ? '<video controls class="detail-video"' + videoSource + "></video>"
          + '<p class="video-placeholder-for-print">'
          + esc(pick("Video tidak dapat dicetak", "Video cannot be printed")) + "</p>"
        : '<p class="chart-empty">' + esc(pick(TEXT.id.videoEmpty, TEXT.en.videoEmpty)) + "</p>")
      + '<div class="video-meta"><p class="video-name">' + esc(data.original_name || "") + "</p>"
      + '<div class="video-meta-row">'
      + '<span class="activity-mtype m-movement-badge" data-mtype="'
      + esc(data.movement_type || "") + '" data-gc-id-label="'
      + esc(data.movement_label || "") + '">' + esc(movementLabel(data)) + "</span>"
      + '<span class="video-date">' + esc(timestamp) + "</span></div></div></div>"
      + '<div class="detail-right">' + scorePanel
      + '<div class="detail-metrics">' + resultMetrics(data, mkind, isStatic) + "</div></div></div>"
      + '<div class="gc-card detail-block"><span class="panel-pill">Feedback</span>'
      + '<ul class="feedback-box">' + feedbacks + "</ul>"
      + '<p class="feedback-notes"><strong>' + esc(pick("Catatan*", "Notes*")) + "</strong>"
      + esc(pick(
        " Jaga postur dan kontrol gerakan di setiap repetisi. Pastikan seluruh tubuh terlihat dalam frame dan kamera stabil agar hasil analisis lebih akurat.",
        " Keep your posture controlled throughout each repetition. Make sure your whole body is visible in frame and the camera is steady for more accurate analysis."
      ))
      + "</p></div>"
      + chartBlock
      + '<div class="detail-actions">'
      + downloadButton(csvUrl, files.csv || "", "Simpan Data Sudut", "Save Angle Data")
      + videoButton(videoUrl, files.video || "", "Simpan Video", "Save Video")
      + '<button type="button" id="btn-print" class="btn btn-fitness btn-sm" onclick="window.print()">'
      + esc(pick("Cetak / Simpan PDF", "Print / Save PDF")) + "</button></div>"
      + '<div class="back-row">'
      + '<a class="btn btn-selected btn-sm" href="/">'
      + esc(pick("Analisis Video Baru", "New Analysis")) + "</a>"
      + '<a class="btn btn-fitness btn-sm" href="/history">'
      + esc(pick("Kembali ke History", "Back to History")) + "</a></div>";
  }

  function resolveMediaUrl(url) {
    if (!url) return Promise.resolve(null);
    if (!API.isRelativePath(url)) return Promise.resolve(url);
    if (state.mediaCache.has(url)) return state.mediaCache.get(url);
    const promise = API.fetchBlob(url).then(function (blob) {
      return URL.createObjectURL(blob);
    }).catch(function (error) {
      if (error.status !== 401) throw error;
      return null;
    });
    state.mediaCache.set(url, promise);
    return promise;
  }

  function revokeMedia() {
    state.mediaCache.forEach(function (promise) {
      promise.then(function (url) {
        if (url && url.startsWith("blob:")) URL.revokeObjectURL(url);
      }).catch(function () { /* ignore */ });
    });
    state.mediaCache.clear();
  }

  function hydrateMedia(root) {
    root.querySelectorAll("[data-media-src]").forEach(function (node) {
      const url = node.dataset.mediaSrc;
      if (!url) return;
      resolveMediaUrl(url).then(function (resolved) {
        if (!resolved || !node.isConnected) return;
        node.src = resolved;
      }).catch(function (error) {
        if (error.status !== 401) {
          node.parentNode && node.parentNode.classList.add("media-error");
        }
      });
    });
  }

  function bindProtectedDownloads(root) {
    root.querySelectorAll("[data-protected-download]").forEach(function (anchor) {
      if (anchor.dataset.gcBound === "1") return;
      anchor.dataset.gcBound = "1";
      anchor.addEventListener("click", function (event) {
        event.preventDefault();
        const url = anchor.dataset.protectedDownload;
        if (!url) return;
        resolveMediaUrl(url).then(function (resolved) {
          if (!resolved) return;
          const link = document.createElement("a");
          link.href = resolved;
          link.download = anchor.dataset.downloadName || "";
          document.body.appendChild(link);
          link.click();
          link.remove();
        }).catch(function (error) {
          if (error.status !== 401) showFlash(errorText(error), "error");
        });
      });
    });
  }

  function renderResult() {
    const root = $("#result-root");
    if (!root || !state.result) return;
    destroyCharts(root);
    root.innerHTML = resultHTML(state.result);
    root.hidden = false;
    root.removeAttribute("aria-busy");
    hydrateMedia(root);
    bindProtectedDownloads(root);
    if (state.result.angle_data && window.GCCharts
        && typeof window.GCCharts.buildAngleChart === "function") {
      window.GCCharts.buildAngleChart($("#angleChart", root), state.result.angle_data);
    }
  }

  function resultError(message) {
    const root = $("#result-root");
    if (!root) return;
    destroyCharts(root);
    root.hidden = false;
    root.removeAttribute("aria-busy");
    root.innerHTML = '<div class="empty-card">' + esc(message) + "</div>";
  }

  function resultJobId() {
    const match = window.location.pathname.match(/\/result\/([^/]+)/);
    if (match) return decodeURIComponent(match[1]);
    return new URLSearchParams(window.location.search).get("job_id") || "";
  }

  async function initResult() {
    if (!API.hasToken()) return;
    const root = $("#result-root");
    if (!root) return;
    const jobId = resultJobId();
    if (!jobId) {
      resultError(pick("ID hasil tidak ditemukan.", "Result ID not found."));
      return;
    }
    if (state.resultJobId && state.resultJobId !== jobId) revokeMedia();
    try {
      const data = await API.result(jobId);
      state.resultJobId = jobId;
      state.result = data;
      renderResult();
    } catch (error) {
      if (error.status === 401) return;
      resultError(errorText(error));
    }
  }

  document.addEventListener("gc:langchange", function () {
    if (pageName() === "history") renderHistory();
    if (pageName() === "result_detail" && state.result) renderResult();
  });

  window.addEventListener("pagehide", revokeMedia);

  document.addEventListener("DOMContentLoaded", function () {
    if (pageName() === "history") initHistoryActions();
    bindLogin();
    bindRegister();
    bindForgotPassword();
    bindResetPassword();
    initAuth();
    if (pageName() === "history") initHistory();
    if (pageName() === "result_detail") initResult();
    if (pageName() === "profile") initProfile();
  });
})();
