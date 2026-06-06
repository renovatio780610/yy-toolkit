/* global pywebview */

const STATUS_KEYS = ["updates", "defender", "onedrive", "network", "password"];

const TAB_LAYOUT = {
  updates: {
    guideSection: "updates",
    sections: [
      {
        actions: [
          { id: "disable_updates", variant: "danger" },
          { id: "enable_updates", variant: "success" },
        ],
      },
    ],
  },
  defender: {
    guideSection: "defender",
    sections: [
      {
        guideKey: "actions.defender_workflow",
        actions: [
          { id: "defender_settings", variant: "primary", step: 1 },
          { id: "disable_defender", variant: "danger", step: 2 },
          { id: "enable_defender", variant: "success" },
        ],
      },
    ],
  },
  cloud: {
    guideSection: "cloud",
    sections: [
      {
        actions: [
          { id: "disable_onedrive", variant: "danger" },
          { id: "enable_onedrive", variant: "success" },
        ],
      },
    ],
  },
  user: {
    custom: "userMgmt",
    guideSection: "user",
  },
  tools: {
    guideSection: "tools",
    sections: [
      {
        actions: [
          { id: "fix_network", variant: "primary" },
          { id: "repair_windows", variant: "primary" },
        ],
      },
    ],
  },
};

const state = {
  strings: {},
  status: {},
  busy: false,
  activeTab: "updates",
  windowMaximized: false,
  brand: "",
  version: "",
  logoUri: null,
  selectedLocalUser: null,
  localUsers: [],
  localUsersCurrent: "",
};

let tabsBuilt = false;
let dialogResolve = null;
let dialogReturnFocus = null;

function t(path, vars = {}) {
  const parts = path.split(".");
  let node = state.strings;
  for (const part of parts) {
    if (!node || typeof node !== "object" || !(part in node)) {
      return path;
    }
    node = node[part];
  }
  let text = typeof node === "string" ? node : path;
  Object.entries(vars).forEach(([key, value]) => {
    text = text.replaceAll(`{${key}}`, String(value));
  });
  return text;
}

function guideSectionUrl(sectionKey) {
  const urls = state.strings.marketing && state.strings.marketing.section_urls;
  if (!urls || !sectionKey) return "";
  return urls[sectionKey] || "";
}

function createGuideLink(sectionKey) {
  const url = guideSectionUrl(sectionKey);
  if (!url.startsWith("http")) return null;
  const link = document.createElement("a");
  link.className = "tab-panel__guide";
  link.href = url;
  link.target = "_blank";
  link.rel = "noopener";
  link.textContent = t("marketing.guide_cta");
  return link;
}

function api() {
  return window.pywebview && window.pywebview.api;
}

function hideAppDialog(value = false) {
  const modal = document.getElementById("app-dialog");
  if (!modal) return;
  modal.setAttribute("hidden", "");
  const resolve = dialogResolve;
  dialogResolve = null;
  const focusTarget = dialogReturnFocus;
  dialogReturnFocus = null;
  focusTarget?.focus();
  resolve?.(value);
}

function setupAppDialog() {
  const modal = document.getElementById("app-dialog");
  if (!modal || modal.dataset.dialogBound) return;
  modal.dataset.dialogBound = "1";

  modal.querySelectorAll("[data-dialog-dismiss]").forEach((el) => {
    el.addEventListener("click", () => hideAppDialog(false));
  });

  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape") return;
    if (modal.hasAttribute("hidden")) return;
    hideAppDialog(false);
  });
}

function showAppDialog({ title, body, buttons, htmlBody = null }) {
  setupAppDialog();
  return new Promise((resolve) => {
    dialogResolve = resolve;
    dialogReturnFocus = document.activeElement;

    const modal = document.getElementById("app-dialog");
    const titleEl = document.getElementById("app-dialog-title");
    const bodyEl = document.getElementById("app-dialog-body");
    const actionsEl = document.getElementById("app-dialog-actions");
    if (!modal || !titleEl || !bodyEl || !actionsEl) {
      resolve(false);
      return;
    }

    titleEl.textContent = title;
    bodyEl.innerHTML = "";
    if (htmlBody) {
      bodyEl.appendChild(htmlBody);
    } else {
      String(body || "")
        .split(/\n\n+/)
        .filter(Boolean)
        .forEach((text) => {
          const p = document.createElement("p");
          p.textContent = text;
          bodyEl.appendChild(p);
        });
    }

    actionsEl.innerHTML = "";
    buttons.forEach(({ label, value, primary = false }) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.textContent = label;
      btn.className = `about-modal__btn ${primary ? "about-modal__btn--primary" : "about-modal__btn--ghost"}`;
      btn.addEventListener("click", () => hideAppDialog(value));
      actionsEl.appendChild(btn);
    });

    modal.removeAttribute("hidden");
    actionsEl.querySelector("button")?.focus();
  });
}

function showConfirm(title, message) {
  return showAppDialog({
    title,
    body: message,
    buttons: [
      { label: t("dialogs.confirm_cancel"), value: false },
      { label: t("dialogs.confirm_ok"), value: true, primary: true },
    ],
  }).then(Boolean);
}

function showAlert(title, message) {
  return showAppDialog({
    title,
    body: message,
    buttons: [{ label: t("dialogs.alert_ok"), value: true, primary: true }],
  });
}

function buildNotesBody(payload) {
  const root = document.createElement("div");
  const lines = [...new Set((payload.warnings || []).filter(Boolean))];
  if (!lines.length) return root;
  lines.forEach((line) => {
    const p = document.createElement("p");
    p.className = "app-dialog__note";
    p.textContent = line;
    root.appendChild(p);
  });
  return root;
}

function buildActionErrorBody(payload) {
  const root = document.createElement("div");
  const failedSteps = (payload.steps || []).filter((step) => !step.ok);
  if (failedSteps.length) {
    failedSteps.forEach((step) => {
      const block = document.createElement("div");
      block.className = "app-dialog__step-fail";
      const label = document.createElement("span");
      label.className = "app-dialog__step-label";
      label.textContent = t(`progress.${step.id}`);
      const detail = document.createElement("p");
      detail.className = "app-dialog__step-detail";
      detail.textContent = (step.errors || []).join("\n");
      block.appendChild(label);
      block.appendChild(detail);
      root.appendChild(block);
    });
  } else if (payload.errors && payload.errors.length) {
    payload.errors.forEach((line) => {
      const p = document.createElement("p");
      p.textContent = line;
      root.appendChild(p);
    });
  }
  return root;
}

function setMessage(text, kind = "info") {
  const el = document.getElementById("message");
  el.textContent = text;
  el.classList.remove("is-error", "is-success");
  if (kind === "error") el.classList.add("is-error");
  if (kind === "success") el.classList.add("is-success");
}

function setBusy(busy, text) {
  state.busy = busy;
  const overlay = document.getElementById("overlay");
  const overlayText = document.getElementById("overlay-text");
  if (busy) {
    overlay.removeAttribute("hidden");
    if (text) overlayText.textContent = text;
  } else {
    overlay.setAttribute("hidden", "");
  }
  document.querySelectorAll(
    ".action-btn, .user-mgmt__refresh, #user-delete, #user-add, #user-password-expiry"
  ).forEach((btn) => {
    btn.disabled = busy;
  });
  renderLocalUserList();
}

function ensureStatusCard(grid, key) {
  let card = grid.querySelector(`[data-status-key="${key}"]`);
  if (card) return card;
  card = document.createElement("article");
  card.className = "status-card";
  card.dataset.statusKey = key;
  card.innerHTML = `
    <div class="status-card__name"></div>
    <div class="status-card__value"></div>
    <div class="status-card__detail" hidden></div>
  `;
  grid.appendChild(card);
  return card;
}

function renderStatus() {
  const grid = document.getElementById("status-grid");
  STATUS_KEYS.forEach((key) => {
    const item = state.status[key] || { state: "unknown", label: "—", detail: "" };
    const card = ensureStatusCard(grid, key);
    card.dataset.state = item.state;
    card.title = item.detail || "";
    card.querySelector(".status-card__name").textContent = t(`status.short_${key}`);
    card.querySelector(".status-card__value").textContent = item.label || "—";
    const detailEl = card.querySelector(".status-card__detail");
    if (item.detail) {
      detailEl.textContent = item.detail;
      detailEl.hidden = false;
    } else {
      detailEl.textContent = "";
      detailEl.hidden = true;
    }
  });
}

function createActionButton(action) {
  const btn = document.createElement("button");
  btn.type = "button";
  btn.dataset.actionId = action.id;
  btn.className = `action-btn action-btn--${action.variant}`;
  if (action.step != null) btn.classList.add("action-btn--has-step");
  btn.disabled = state.busy;
  const stepBadge =
    action.step != null
      ? `<span class="action-btn__step" aria-hidden="true">${action.step}</span>`
      : "";
  btn.innerHTML = `
    ${stepBadge}
    <span class="action-btn__title">${t(`actions.${action.id}`)}</span>
    <span class="action-btn__hint">${t(`actions.${action.id}_hint`)}</span>
  `;
  btn.addEventListener("click", () => onAction(action.id));
  return btn;
}

function equalizeActionCardHeights() {
  document.querySelectorAll(".action-group__grid").forEach((grid) => {
    const buttons = [...grid.querySelectorAll(":scope > .action-btn")];
    buttons.forEach((btn) => {
      btn.style.minHeight = "";
    });
    for (let i = 0; i < buttons.length; i += 2) {
      const pair = buttons.slice(i, i + 2);
      if (pair.length < 2) continue;
      const maxH = Math.max(...pair.map((el) => el.offsetHeight));
      pair.forEach((el) => {
        el.style.minHeight = `${maxH}px`;
      });
    }
  });
}

function scheduleEqualizeActionCards() {
  requestAnimationFrame(() => {
    requestAnimationFrame(equalizeActionCardHeights);
  });
}

function switchTab(tabKey) {
  state.activeTab = tabKey;
  document.querySelectorAll(".tab").forEach((btn) => {
    btn.classList.toggle("is-active", btn.dataset.tab === tabKey);
  });
  document.querySelectorAll(".tab-panel").forEach((panel) => {
    panel.classList.toggle("is-active", panel.dataset.tab === tabKey);
  });
  if (tabKey === "user") {
    void refreshLocalUserList();
  }
}

function buildUserMgmtPanel() {
  const root = document.createElement("div");
  root.className = "user-mgmt";
  root.innerHTML = `
    <section class="user-mgmt__block">
      <div class="user-mgmt__head">
        <h3 class="user-mgmt__title" data-i18n="user_mgmt.list_title"></h3>
        <button type="button" class="user-mgmt__refresh" id="user-refresh"></button>
      </div>
      <p class="user-mgmt__hint" id="user-list-hint" data-i18n="user_mgmt.list_hint"></p>
      <p class="user-mgmt__current" id="user-current"></p>
      <div class="user-mgmt__list-wrap">
        <ul class="user-mgmt__list" id="user-list" role="listbox" aria-label="Local users"></ul>
      </div>
      <button type="button" class="action-btn action-btn--danger user-mgmt__delete" id="user-delete" disabled></button>
      <div class="user-mgmt__divider" role="separator"></div>
      <h4 class="user-mgmt__subtitle" data-i18n="user_mgmt.add_title"></h4>
      <div class="user-mgmt__form">
        <div class="user-mgmt__form-row">
          <label class="user-mgmt__field">
            <span data-i18n="user_mgmt.username"></span>
            <input type="text" id="user-new-name" autocomplete="off" maxlength="20" />
          </label>
          <label class="user-mgmt__field">
            <span data-i18n="user_mgmt.password"></span>
            <input type="password" id="user-new-pass" autocomplete="new-password" />
          </label>
        </div>
        <button type="button" class="action-btn action-btn--primary user-mgmt__add" id="user-add"></button>
      </div>
      <div class="user-mgmt__divider" role="separator"></div>
      <button
        type="button"
        class="action-btn action-btn--primary user-mgmt__password-expiry"
        id="user-password-expiry"
      ></button>
    </section>
  `;

  root.querySelector("#user-refresh").addEventListener("click", () => void refreshLocalUserList());
  root.querySelector("#user-delete").addEventListener("click", () => void onDeleteLocalUser());
  root.querySelector("#user-add").addEventListener("click", () => void onAddLocalUser());
  root.querySelector("#user-password-expiry").addEventListener("click", () => {
    onAction("disable_password_expiry");
  });
  root.querySelector("#user-list").addEventListener("click", (event) => {
    const item = event.target.closest(".user-mgmt__item");
    if (!item) return;
    state.selectedLocalUser = item.dataset.username || null;
    renderLocalUserList();
  });

  return root;
}

function updateUserMgmtTexts() {
  document.querySelectorAll(".user-mgmt [data-i18n]").forEach((el) => {
    el.textContent = t(el.dataset.i18n);
  });
  const refreshBtn = document.getElementById("user-refresh");
  const deleteBtn = document.getElementById("user-delete");
  const addBtn = document.getElementById("user-add");
  const passwordBtn = document.getElementById("user-password-expiry");
  if (refreshBtn) refreshBtn.textContent = t("user_mgmt.refresh");
  if (deleteBtn) deleteBtn.textContent = t("user_mgmt.delete_button");
  if (addBtn) addBtn.textContent = t("user_mgmt.add_button");
  if (passwordBtn) passwordBtn.textContent = t("actions.disable_password_expiry");
  renderLocalUserList();
}

function renderLocalUserList() {
  const listEl = document.getElementById("user-list");
  const currentEl = document.getElementById("user-current");
  const deleteBtn = document.getElementById("user-delete");
  if (!listEl) return;

  const current = state.localUsersCurrent;
  if (currentEl) {
    currentEl.textContent = current
      ? t("user_mgmt.current_user", { name: current })
      : "";
    currentEl.hidden = !current;
  }

  listEl.innerHTML = "";
  if (!state.localUsers.length) {
    const empty = document.createElement("li");
    empty.className = "user-mgmt__empty";
    empty.textContent = t("user_mgmt.empty");
    listEl.appendChild(empty);
  } else {
    state.localUsers.forEach((user) => {
      const li = document.createElement("li");
      li.className = "user-mgmt__item";
      li.dataset.username = user.name;
      li.setAttribute("role", "option");
      if (user.name === state.selectedLocalUser) {
        li.classList.add("is-selected");
        li.setAttribute("aria-selected", "true");
      } else {
        li.setAttribute("aria-selected", "false");
      }
      if (user.protected) li.classList.add("is-protected");
      if (user.current) li.classList.add("is-current");

      const name = document.createElement("span");
      name.className = "user-mgmt__item-name";
      name.textContent = user.name;
      li.appendChild(name);

      const meta = document.createElement("span");
      meta.className = "user-mgmt__item-meta";
      const tags = [];
      if (user.current) tags.push(t("user_mgmt.current_badge"));
      if (user.protected) tags.push(t("user_mgmt.protected"));
      else tags.push(user.enabled ? t("user_mgmt.enabled") : t("user_mgmt.disabled"));
      meta.textContent = tags.join(" · ");
      li.appendChild(meta);

      listEl.appendChild(li);
    });
  }

  if (deleteBtn) {
    const selected = state.localUsers.find((u) => u.name === state.selectedLocalUser);
    const canDelete = Boolean(selected && !selected.protected && !selected.current);
    deleteBtn.disabled = state.busy || !canDelete;
    deleteBtn.title = canDelete ? "" : t("user_mgmt.select_hint");
  }
}

function applyLocalUsersPayload(payload) {
  if (!payload || !Array.isArray(payload.users)) return;
  state.localUsers = payload.users;
  state.localUsersCurrent = payload.current || "";
  if (
    state.selectedLocalUser &&
    !state.localUsers.some((user) => user.name === state.selectedLocalUser)
  ) {
    state.selectedLocalUser = null;
  }
  renderLocalUserList();
}

async function refreshLocalUserList() {
  const a = api();
  if (!a || typeof a.list_local_users !== "function") return;
  const listEl = document.getElementById("user-list");
  if (listEl) {
    listEl.innerHTML = `<li class="user-mgmt__empty">${t("user_mgmt.loading")}</li>`;
  }
  try {
    const data = await a.list_local_users();
    applyLocalUsersPayload(data);
    if (data.error) {
      setMessage(data.error, "error");
    }
  } catch (err) {
    setMessage(String(err), "error");
    renderLocalUserList();
  }
}

async function onAddLocalUser() {
  if (state.busy) return;
  const nameInput = document.getElementById("user-new-name");
  const passInput = document.getElementById("user-new-pass");
  if (!nameInput || !passInput) return;
  const username = nameInput.value.trim();
  const password = passInput.value;
  if (!username) {
    setMessage(t("errors.user_name_empty"), "error");
    return;
  }
  const confirmKey = password ? "user_mgmt.confirm_add" : "user_mgmt.confirm_add_no_password";
  if (!(await showConfirm(t("confirm.title"), t(confirmKey, { name: username })))) {
    return;
  }
  const a = api();
  if (!a || typeof a.add_local_user !== "function") return;
  setBusy(true, t("user_mgmt.adding"));
  try {
    await a.add_local_user(username, password);
  } catch (err) {
    setBusy(false);
    setMessage(String(err), "error");
  }
}

async function onDeleteLocalUser() {
  if (state.busy) return;
  const username = state.selectedLocalUser;
  if (!username) {
    setMessage(t("user_mgmt.select_hint"), "error");
    return;
  }
  if (!(await showConfirm(t("confirm.title"), t("user_mgmt.confirm_delete", { name: username })))) {
    return;
  }
  const a = api();
  if (!a || typeof a.delete_local_user !== "function") return;
  setBusy(true, t("user_mgmt.deleting"));
  try {
    await a.delete_local_user(username);
  } catch (err) {
    setBusy(false);
    setMessage(String(err), "error");
  }
}

function buildTabs() {
  const tabsEl = document.getElementById("tabs");
  const panelsEl = document.getElementById("tab-panels");
  tabsEl.innerHTML = "";
  panelsEl.innerHTML = "";

  Object.keys(TAB_LAYOUT).forEach((tabKey) => {
    const tabBtn = document.createElement("button");
    tabBtn.type = "button";
    tabBtn.dataset.tab = tabKey;
    tabBtn.className = "tab" + (tabKey === state.activeTab ? " is-active" : "");
    tabBtn.textContent = t(`tabs.${tabKey}`);
    tabBtn.addEventListener("click", () => switchTab(tabKey));
    tabsEl.appendChild(tabBtn);

    const panel = document.createElement("div");
    panel.className = "tab-panel" + (tabKey === state.activeTab ? " is-active" : "");
    panel.dataset.tab = tabKey;

    const guideLink = createGuideLink(TAB_LAYOUT[tabKey].guideSection);
    if (guideLink) panel.appendChild(guideLink);

    if (TAB_LAYOUT[tabKey].custom === "userMgmt") {
      panel.appendChild(buildUserMgmtPanel());
    }

    (TAB_LAYOUT[tabKey].sections || []).forEach((section) => {
      const hasMeta = section.titleKey || section.guideKey;
      const group = document.createElement("div");
      group.className = "action-group" + (hasMeta ? " action-group--labeled" : "");

      if (section.titleKey) {
        const heading = document.createElement("h3");
        heading.className = "action-group__title";
        heading.dataset.i18n = section.titleKey;
        heading.textContent = t(section.titleKey);
        group.appendChild(heading);
      }
      if (section.guideKey) {
        const guide = document.createElement("p");
        guide.className = "action-group__guide";
        guide.dataset.i18n = section.guideKey;
        guide.textContent = t(section.guideKey);
        group.appendChild(guide);
      }

      const grid = document.createElement("div");
      grid.className = "action-group__grid";
      section.actions.forEach((action) => grid.appendChild(createActionButton(action)));
      group.appendChild(grid);
      panel.appendChild(group);
    });
    panelsEl.appendChild(panel);
  });
  tabsBuilt = true;
  scheduleEqualizeActionCards();
}

function renderTabs(forceRebuild = false) {
  if (forceRebuild || !tabsBuilt) {
    buildTabs();
    return;
  }
  switchTab(state.activeTab);
  document.querySelectorAll(".tab").forEach((btn) => {
    btn.textContent = t(`tabs.${btn.dataset.tab}`);
  });
}

function updateMaximizeButton(maximized = state.windowMaximized) {
  state.windowMaximized = maximized;
  const maxBtn = document.getElementById("win-maximize");
  if (!maxBtn) return;
  const label = maximized ? t("window.restore") : t("window.maximize");
  maxBtn.title = label;
  maxBtn.setAttribute("aria-label", label);
}

function updateHeroHeader() {
  setupWindowChrome();
}

function syncAboutModalLogo() {
  const img = document.getElementById("about-modal-logo");
  const fallback = document.getElementById("about-modal-logo-fallback");
  if (!img || !fallback) return;
  if (state.logoUri) {
    img.src = state.logoUri;
    img.alt = state.brand;
    img.hidden = false;
    fallback.hidden = true;
  } else {
    img.hidden = true;
    fallback.hidden = false;
    fallback.textContent = (state.brand || "?").charAt(0);
  }
}

function updateAboutModal() {
  const title = document.getElementById("about-modal-title");
  const tagline = document.getElementById("about-modal-tagline");
  const body = document.getElementById("about-modal-body");
  const closeBtn = document.getElementById("about-modal-close-btn");
  const dismissBtn = document.getElementById("about-modal-x");
  const website = document.getElementById("about-modal-website");
  if (!title || !body) return;

  title.textContent = t("about.title");
  if (tagline) {
    const subtitle = t("app.header_subtitle");
    tagline.textContent = state.version
      ? `${subtitle} · ${t("about.version_line", { version: state.version })}`
      : subtitle;
  }

  body.innerHTML = "";
  const paragraphs = t("about.body").split(/\n\n+/).filter(Boolean);
  paragraphs.forEach((text, index) => {
    const p = document.createElement("p");
    p.textContent = text;
    if (index === paragraphs.length - 1 && paragraphs.length > 1) {
      p.className = "about-modal__meta";
    }
    body.appendChild(p);
  });

  const closeLabel = t("window.close");
  if (closeBtn) closeBtn.textContent = closeLabel;
  if (dismissBtn) dismissBtn.setAttribute("aria-label", closeLabel);

  const url = t("marketing.website_url");
  if (website) {
    if (url && url.startsWith("http")) {
      website.href = url;
      website.textContent = t("marketing.website_cta");
      website.hidden = false;
    } else {
      website.hidden = true;
    }
  }

  syncAboutModalLogo();
}

function showAbout() {
  updateAboutModal();
  const modal = document.getElementById("about-modal");
  if (!modal) return;
  modal.removeAttribute("hidden");
  const closeBtn = document.getElementById("about-modal-close-btn");
  closeBtn?.focus();
}

function hideAbout() {
  const modal = document.getElementById("about-modal");
  if (!modal) return;
  modal.setAttribute("hidden", "");
  document.getElementById("about-btn")?.focus();
}

function setupAboutModal() {
  const modal = document.getElementById("about-modal");
  if (!modal || modal.dataset.aboutBound) return;
  modal.dataset.aboutBound = "1";

  modal.querySelectorAll("[data-about-close]").forEach((el) => {
    el.addEventListener("click", hideAbout);
  });

  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape") return;
    if (modal.hasAttribute("hidden")) return;
    hideAbout();
  });
}

function setupAboutButton() {
  const btn = document.getElementById("about-btn");
  if (!btn || btn.dataset.aboutBound) return;
  btn.dataset.aboutBound = "1";
  btn.addEventListener("click", showAbout);
}

function updatePageTexts() {
  updateHeroHeader();
  document.title = t("app.window_title");

  const statusTitle = document.getElementById("status-title");
  const actionsTitle = document.getElementById("actions-title");
  const langLabel = document.getElementById("lang-label");
  const aboutBtn = document.getElementById("about-btn");
  if (statusTitle) statusTitle.textContent = t("status.section_title");
  if (actionsTitle) actionsTitle.textContent = t("actions.section_title");
  if (langLabel) langLabel.textContent = t("lang.label");
  if (aboutBtn) aboutBtn.textContent = t("about.button");

  document.querySelectorAll(".tab[data-tab]").forEach((btn) => {
    btn.textContent = t(`tabs.${btn.dataset.tab}`);
  });

  document.querySelectorAll(".tab-panel__guide").forEach((link) => {
    const panel = link.closest(".tab-panel");
    const tabKey = panel && panel.dataset.tab;
    const sectionKey = tabKey && TAB_LAYOUT[tabKey] && TAB_LAYOUT[tabKey].guideSection;
    const url = guideSectionUrl(sectionKey);
    if (url.startsWith("http")) {
      link.href = url;
      link.textContent = t("marketing.guide_cta");
      link.hidden = false;
    } else {
      link.hidden = true;
    }
  });

  document.querySelectorAll("[data-i18n]").forEach((el) => {
    el.textContent = t(el.dataset.i18n);
  });

  document.querySelectorAll(".action-btn[data-action-id]").forEach((btn) => {
    const id = btn.dataset.actionId;
    const title = btn.querySelector(".action-btn__title");
    const hint = btn.querySelector(".action-btn__hint");
    if (title) title.textContent = t(`actions.${id}`);
    if (hint) hint.textContent = t(`actions.${id}_hint`);
  });

  const footer = document.getElementById("footer");
  const link = document.getElementById("footer-link");
  const url = t("marketing.website_url");
  if (url && url.startsWith("http")) {
    link.href = url;
    link.textContent = t("marketing.website_cta");
    link.hidden = false;
    footer.hidden = false;
  } else {
    link.hidden = true;
    footer.hidden = true;
  }

  const overlayText = document.getElementById("overlay-text");
  if (overlayText) overlayText.textContent = t("app.overlay_working");

  updateAboutModal();
  updateUserMgmtTexts();

  scheduleEqualizeActionCards();
}

function applyStrings() {
  updatePageTexts();
}

function setupWindowChrome() {
  const titleEl = document.getElementById("win-title");
  if (titleEl) titleEl.textContent = t("app.window_title");

  const minBtn = document.getElementById("win-minimize");
  const closeBtn = document.getElementById("win-close");
  if (minBtn) {
    minBtn.title = t("window.minimize");
    minBtn.setAttribute("aria-label", t("window.minimize"));
  }
  if (closeBtn) {
    closeBtn.title = t("window.close");
    closeBtn.setAttribute("aria-label", t("window.close"));
  }
  updateMaximizeButton();

  document.querySelectorAll("[data-win]").forEach((btn) => {
    if (btn.dataset.winBound) return;
    btn.dataset.winBound = "1";
    btn.addEventListener("click", async (event) => {
      event.stopPropagation();
      const a = api();
      if (!a) return;
      await a.window_action(btn.dataset.win);
      if (btn.dataset.win === "toggle_maximize") {
        const result = await a.is_maximized();
        updateMaximizeButton(Boolean(result && result.maximized));
      }
    });
  });
}

async function onAction(actionId, force = false) {
  if (state.busy) return;
  const confirmKey = `confirm.${actionId}`;
  const confirmText = t(confirmKey);
  if (confirmText !== confirmKey && !force) {
    if (!(await showConfirm(t("confirm.title"), confirmText))) {
      return;
    }
  }
  const a = api();
  if (!a) return;
  setBusy(true, t("app.overlay_working"));
  try {
    await a.run_action(actionId, force);
  } catch (err) {
    setBusy(false);
    setMessage(String(err), "error");
  }
}

function onBackendEvent(payload) {
  if (payload.type === "status_ready") {
    state.status = payload.status;
    renderStatus();
    return;
  }
  if (payload.type === "status_error") {
    setMessage(payload.message, "error");
    return;
  }
  if (payload.type === "progress") {
    setMessage(payload.message);
    return;
  }
  if (payload.type === "action_complete") {
    void handleActionComplete(payload);
  }
}

async function handleActionComplete(payload) {
  setBusy(false);
  if (payload.users) {
    applyLocalUsersPayload(payload.users);
    const nameInput = document.getElementById("user-new-name");
    const passInput = document.getElementById("user-new-pass");
    if (payload.ok && nameInput && passInput) {
      nameInput.value = "";
      passInput.value = "";
    }
  }
  if (payload.status) state.status = payload.status;
  renderStatus();
  if (payload.action_id === "enable_defender" || payload.action_id === "disable_defender") {
    window.setTimeout(() => void refreshStatusBackground(), 3500);
  }
  if (payload.action_id === "enable_updates" || payload.action_id === "disable_updates") {
    window.setTimeout(() => void refreshStatusBackground(), 2500);
  }
  if (payload.tamper || payload.rtp) {
    const titleKey = payload.tamper ? "dialogs.tamper_title" : "dialogs.rtp_title";
    const proceed = await showConfirm(t(titleKey), payload.message);
    if (proceed) {
      onAction("disable_defender", true);
      return;
    }
    if (await showConfirm(t("confirm.title"), t("dialogs.open_security_confirm"))) {
      api().run_action("defender_settings", false);
    }
    return;
  }
  const kind = payload.ok ? "success" : "error";
  setMessage(payload.message, kind);
  const failedSteps = (payload.steps || []).filter((step) => !step.ok);
  if (payload.warnings && payload.warnings.length) {
    await showAppDialog({
      title: t("dialogs.notes_title"),
      body: "",
      htmlBody: buildNotesBody(payload),
      buttons: [{ label: t("dialogs.alert_ok"), value: true, primary: true }],
    });
  } else if (!payload.ok && (failedSteps.length || (payload.errors && payload.errors.length))) {
    await showAppDialog({
      title: t("dialogs.warning_title"),
      body: "",
      htmlBody: buildActionErrorBody(payload),
      buttons: [{ label: t("dialogs.alert_ok"), value: true, primary: true }],
    });
  }
}

async function refreshStatusBackground() {
  const a = api();
  if (!a) return;
  await a.refresh_status_async();
}

function refreshBrandDisplay() {
  const img = document.getElementById("brand-logo");
  const fallback = document.getElementById("logo-fallback");
  const title = document.getElementById("brand-title");
  if (img && !img.hidden) img.alt = state.brand;
  if (fallback && !fallback.hidden) {
    fallback.textContent = (state.brand || "?").charAt(0);
  }
  const textBlock = document.getElementById("brand-text");
  if (title && textBlock && !textBlock.hidden) title.textContent = state.brand;
  syncAboutModalLogo();
}

async function onLanguageChange(code) {
  const a = api();
  if (!a) return;
  const data = await a.set_language(code);
  state.strings = data.strings;
  if (data.brand) state.brand = data.brand;
  refreshBrandDisplay();
  applyStrings();
  setMessage(t("app.welcome"));
  void refreshStatusBackground();
}

function setupLanguageSelect(languages, current) {
  const select = document.getElementById("lang-select");
  select.innerHTML = "";
  languages.forEach((lang) => {
    const opt = document.createElement("option");
    opt.value = lang.code;
    opt.textContent = lang.label;
    if (lang.code === current) opt.selected = true;
    select.appendChild(opt);
  });
  select.onchange = () => onLanguageChange(select.value);
}

function setupBrand(init) {
  state.brand = init.brand || "";
  state.logoUri = init.logo_uri || null;
  const block = document.getElementById("brand-block");
  const heroInner = document.querySelector(".hero__inner");
  const textBlock = document.getElementById("brand-text");
  const wrap = document.getElementById("logo-wrap");
  const img = document.getElementById("brand-logo");
  const fallback = document.getElementById("logo-fallback");
  if (init.logo_uri) {
    img.src = init.logo_uri;
    img.hidden = false;
    fallback.hidden = true;
    textBlock.hidden = true;
    block.classList.add("brand--logo-only");
    wrap.classList.add("brand__logo-wrap--hero");
    heroInner?.classList.add("hero__inner--logo");
  } else {
    img.hidden = true;
    fallback.hidden = false;
    textBlock.hidden = false;
    block.classList.remove("brand--logo-only");
    wrap.classList.remove("brand__logo-wrap--hero");
    heroInner?.classList.remove("hero__inner--logo");
  }
  refreshBrandDisplay();
}

async function bootstrap() {
  setBusy(false);

  const ready = await new Promise((resolve) => {
    if (window.pywebview && window.pywebview.api) {
      resolve(true);
      return;
    }
    window.addEventListener("pywebviewready", () => resolve(true), { once: true });
    setTimeout(() => resolve(!!api()), 8000);
  });
  if (!ready || !api()) {
    setMessage("pywebview API not available", "error");
    setBusy(false);
    return;
  }

  try {
    const init = await api().get_init();
    state.strings = init.strings;
    state.status = init.status;
    state.version = init.version || "";
    setupBrand(init);
    setupAppDialog();
    setupAboutModal();
    setupAboutButton();
    setupLanguageSelect(init.languages, init.language);
    buildTabs();
    applyStrings();
    renderStatus();
    if (state.activeTab === "user") {
      void refreshLocalUserList();
    }
    setMessage(t("app.welcome"));
    setBusy(false);
  } catch (err) {
    setBusy(false);
    setMessage(String(err), "error");
  }
}

window.app = { onBackendEvent, bootstrap };
window.addEventListener("DOMContentLoaded", bootstrap);
window.addEventListener("resize", scheduleEqualizeActionCards);
