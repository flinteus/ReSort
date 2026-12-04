"use strict";

const byId = (id) => document.getElementById(id);
const state = {
  tokens: null,
  accountSession: null,
  refresh: null,
  materials: [],
  photo: null,
  guidance: null,
  preview: null,
  confirmation: null,
  registering: false,
  pointQuery: null,
  pointOffset: 0,
  pointRequest: null,
  progressRequest: null,
  achievementCatalogue: null,
};

function element(tag, text, parent) {
  const node = document.createElement(tag);
  node.textContent = text;
  parent.append(node);
  return node;
}

function sourceLink(parent, label, url) {
  const parsed = new URL(url);
  if (!["https:", "http:"].includes(parsed.protocol)) return;
  const link = element("a", label, parent);
  link.href = parsed.href;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
}

async function api(path, { method = "GET", data, headers = {}, auth = true, blob = false } = {}) {
  const tokens = state.tokens;
  const send = async (session) => {
    const requestHeaders = new Headers(headers);
    if (auth && session) requestHeaders.set("Authorization", "Bearer " + session.access_token);
    const isForm = data instanceof FormData;
    if (data && !isForm) requestHeaders.set("Content-Type", "application/json");
    try {
      return await fetch("/api/v1" + path, {
        method, headers: requestHeaders, body: isForm ? data : JSON.stringify(data),
      });
    } catch {
      throw new Error("Связь с сервером прервалась. Попробуйте ещё раз.");
    }
  };

  let response = await send(tokens);
  if (response.status === 401 && auth && tokens) {
    if (state.tokens === tokens) {
      state.refresh ??= api("/auth/refresh", {
        method: "POST", data: { refresh_token: tokens.refresh_token }, auth: false,
      }).then(({ body }) => { state.tokens = body; }).catch((error) => {
        if (error.status === 401) resetAccount();
        throw error;
      }).finally(() => { state.refresh = null; });
      await state.refresh;
    }
    if (state.tokens) response = await send(state.tokens);
  }
  if (!response.ok) {
    const messages = {
      401: "Проверьте логин и пароль или войдите снова.",
      404: "Запись не найдена.",
      409: "Действие уже выполнено или достигнут лимит.",
      413: "Фото превышает допустимый размер.",
      415: "Не удалось открыть фото. Выберите JPEG, PNG или WebP.",
      422: "Проверьте введённые данные.",
      429: "Модель обрабатывает другое фото. Попробуйте ещё раз."
    };
    const error = new Error(messages[response.status] || "Сервис временно недоступен. Попробуйте ещё раз.");
    error.status = response.status;
    throw error;
  }
  if (response.status === 204) return { status: response.status, body: null };
  return { status: response.status, body: blob ? await response.blob() : await response.json() };
}

function resetPhoto() {
  const file = byId("photo");
  file.value = "";
  if (state.preview) URL.revokeObjectURL(state.preview);
  state.preview = null;
  state.photo = null;
  state.guidance = null;
  state.confirmation = null;
  byId("preview").removeAttribute("src");
  byId("preview").hidden = true;
  byId("photo-status").textContent = "";
  byId("guidance").textContent = "Загрузите фото одного предмета.";
  byId("analyze").hidden = true;
  byId("confirm").hidden = true;
}

function resetAccount() {
  state.tokens = null;
  state.accountSession = null;
  state.materials = [];
  byId("account").textContent = "Войти";
  state.progressRequest = null;
  byId("history").hidden = true;
  byId("history-list").replaceChildren();
  byId("tree-personal").hidden = true;
  byId("tree-guest").hidden = false;
  byId("stage").textContent = "Семя";
  byId("plant").dataset.level = "0";
  byId("tree-progress").value = 0;
  byId("progress-status").textContent = "";
  renderAwards(state.achievementCatalogue || [], [], null);
  byId("sort-status").textContent = "";
  byId("guidance").replaceChildren();
  renderMaterials();
  resetPhoto();
}

function renderMaterials() {
  const pointSelect = byId("point-material");
  const selected = pointSelect.value;
  pointSelect.replaceChildren(new Option("Все материалы", ""));
  for (const [label, value] of [["Пластик", "plastic"], ["Бумага", "paper"], ["Стекло", "glass"], ["Металл", "metal"], ["Электроника", "electronics"], ["Опасные отходы", "hazardous"], ["Органика и растительные остатки", "organic"]]) {
    pointSelect.add(new Option(label, "category:" + value));
  }
  for (const material of state.materials) {
    pointSelect.add(new Option(material.material_name, material.material_code));
  }
  if ([...pointSelect.options].some((option) => option.value === selected)) pointSelect.value = selected;
}

function showAuth() {
  const dialog = byId("auth-dialog");
  if (!dialog.open) dialog.showModal();
}

function authMode(registering) {
  state.registering = registering;
  byId("auth-title").textContent = registering ? "Создать аккаунт" : "Вход в ReSort";
  byId("submit-auth").textContent = registering ? "Зарегистрироваться" : "Войти";
  byId("switch-auth").textContent = registering ? "Уже есть аккаунт" : "Создать аккаунт";
  byId("password").minLength = registering ? 8 : 1;
  byId("password").autocomplete = registering ? "new-password" : "current-password";
  byId("auth-status").textContent = "";
}

byId("close-auth").onclick = () => byId("auth-dialog").close();
byId("auth-dialog").addEventListener("close", () => { byId("password").value = ""; });
byId("switch-auth").onclick = () => authMode(!state.registering);
byId("progress-login").onclick = () => {
  authMode(false);
  showAuth();
};
byId("account").onclick = async () => {
  if (!state.tokens) {
    authMode(false);
    showAuth();
    return;
  }
  const button = byId("account");
  button.disabled = true;
  try {
    await api("/auth/logout", { method: "POST" });
    resetAccount();
  } catch (error) {
    byId("sort-status").textContent = error.message;
  } finally {
    button.disabled = false;
  }
};

byId("auth-form").onsubmit = async (event) => {
  event.preventDefault();
  const submit = byId("submit-auth");
  const status = byId("auth-status");
  const data = { username: byId("username").value, password: byId("password").value };
  submit.disabled = true;
  byId("switch-auth").disabled = true;
  status.textContent = "";
  try {
    if (state.registering) {
      await api("/auth/register", { method: "POST", data, auth: false });
      authMode(false);
    }
    const { body } = await api("/auth/login", { method: "POST", data, auth: false });
    state.tokens = body;
    state.accountSession = Symbol();
    byId("account").textContent = "Выйти";
    byId("auth-dialog").close();
    byId("tree-guest").hidden = true;
    await Promise.all([loadMaterials(), loadProgress(), restorePendingPhoto()]);
  } catch (error) {
    status.textContent = error.status === 409 ? "Этот логин уже занят." : error.message;
  } finally {
    submit.disabled = false;
    byId("switch-auth").disabled = false;
  }
};

async function loadMaterials() {
  try {
    const { body } = await api("/waste/materials?region_code=general");
    if (!state.tokens) return;
    state.materials = body;
    renderMaterials();
  } catch (error) {
    byId("sort-status").textContent = error.message;
  }
}

function showPhoto(photo, image, message) {
  resetPhoto();
  state.photo = photo;
  state.preview = URL.createObjectURL(image);
  byId("preview").src = state.preview;
  byId("preview").hidden = false;
  byId("photo-status").textContent = message;
  byId("sort-status").textContent = "";
}

async function restorePendingPhoto() {
  const accountSession = state.accountSession;
  try {
    const { body: photo } = await api("/photos/pending");
    if (!photo || state.accountSession !== accountSession) return;
    const { body: image } = await api("/photos/" + photo.id + "/content", { blob: true });
    if (state.accountSession !== accountSession || state.photo || byId("photo").disabled) return;
    showPhoto(photo, image, "Восстановлено последнее загруженное фото.");
    await analyzePhoto();
  } catch (error) {
    if (state.accountSession === accountSession && !state.photo && !byId("photo").disabled) {
      byId("photo-status").textContent = "Не удалось восстановить фото. " + error.message;
    }
  }
}

byId("photo").onchange = async (event) => {
  const field = event.target;
  const file = field.files[0];
  if (!file) return;
  const status = byId("photo-status");
  if (!state.tokens) {
    field.value = "";
    status.textContent = "Войдите, чтобы загрузить фото.";
    showAuth();
    return;
  }
  field.disabled = true;
  byId("confirm").disabled = true;
  status.textContent = "Загружаем фото…";
  const accountSession = state.accountSession;
  try {
    if (file.size > 10 * 1024 * 1024) throw new Error("Выберите фото размером до 10 МиБ.");
    const form = new FormData();
    form.append("file", file);
    const { body } = await api("/photos", { method: "POST", data: form });
    if (state.accountSession !== accountSession) return;
    showPhoto(body, file, "Фото загружено.");
    await analyzePhoto();
  } catch (error) {
    status.textContent = error.message + (state.photo ? " Предыдущее фото сохранено." : "");
  } finally {
    field.disabled = false;
    field.value = "";
    byId("confirm").disabled = false;
  }
};

async function analyzePhoto({ recheck = false } = {}) {
  const photo = state.photo;
  if (!photo) return;
  const target = byId("guidance");
  const button = byId("analyze");
  button.hidden = true;
  state.guidance = null;
  byId("confirm").hidden = true;
  target.textContent = recheck ? "Перепроверяем фото…" : "Распознаём предмет и ищем рекомендации…";
  try {
    const path = "/photos/" + photo.id + "/recognition" + (recheck ? "?recheck=true" : "");
    const { body } = await api(path, { method: "POST" });
    if (state.photo !== photo) return;
    target.replaceChildren();
    if (!body.guidance) {
      element("p", body.clarification_question || "В справочнике пока нет рекомендаций для этого материала.", target);
      button.hidden = false;
      return;
    }
    const guide = body.guidance;
    element("p", "Категория: " + guide.material_name, target);
    element("h4", "Как подготовить и куда деть", target);
    const steps = element("ol", "", target);
    for (const step of guide.preparation_steps) element("li", step, steps);
    if (guide.restrictions.length) {
      element("h4", "Ограничения", target);
      const restrictions = element("ul", "", target);
      for (const restriction of guide.restrictions) element("li", restriction, restrictions);
    }
    element("h4", "Влияние на природу", target);
    element("p", guide.environmental_impact, target);
    const sources = element("ul", "", target);
    for (const source of guide.sources) sourceLink(element("li", "", sources), source.title, source.url);
    button.hidden = false;
    state.guidance = guide;
    byId("confirm").hidden = false;
  } catch (error) {
    if (state.photo !== photo) return;
    target.textContent = error.status === 503 ? "Распознавание временно недоступно."
      : error.status === 409 ? "Это фото уже зачтено." : error.message;
    button.hidden = false;
  }
}

byId("analyze").onclick = () => analyzePhoto({ recheck: true });

byId("confirm").onclick = async () => {
  const material = state.guidance;
  if (!material || !state.photo) return;
  const control = byId("confirm");
  const status = byId("sort-status");
  const data = {
    photo_id: state.photo.id, material_code: material.material_code,
    region_code: material.region_code, collection_point_id: null, confirmed: true,
  };
  if (state.confirmation?.material !== material.material_code) {
    state.confirmation = { material: material.material_code, key: crypto.randomUUID() };
  }
  control.disabled = true;
  byId("analyze").disabled = true;
  byId("photo").disabled = true;
  status.textContent = "Сохраняем сортировку…";
  try {
    const result = await api("/sorting-events", {
      method: "POST", data, headers: { "Idempotency-Key": state.confirmation.key },
    });
    if (!state.tokens) return;
    resetPhoto();
    const names = result.status === 201 ? result.body.awarded_achievements.map((item) => item.name) : [];
    status.textContent = names.length ? "Получены достижения — " + names.join(", ") : "Сортировка сохранена.";
    await loadProgress();
  } catch (error) {
    status.textContent = error.status === 409 ? "Это фото уже зачтено." : error.message;
  } finally {
    control.disabled = false;
    byId("analyze").disabled = false;
    byId("photo").disabled = false;
  }
};

const progressDate = new Intl.DateTimeFormat("ru", { dateStyle: "medium" });

function renderAwards(catalogue, earned, tree) {
  const list = byId("awards");
  const count = byId("awards-count");
  const received = new Map(earned.map((award) => [award.code, award]));
  const metrics = tree && { sorting_count: tree.sorting_count, distinct_materials: tree.distinct_materials };
  list.replaceChildren();
  count.hidden = !tree;
  count.textContent = tree ? received.size + " из " + catalogue.length + " получено" : "";
  for (const award of catalogue) {
    const unlocked = received.get(award.code);
    const card = element("li", "", list);
    card.className = unlocked ? "award earned" : "award";
    element("span", unlocked ? "✓" : "◇", card).className = "award-icon";
    card.firstElementChild.setAttribute("aria-hidden", "true");
    const content = element("div", "", card);
    element("h3", award.name, content);
    element("p", award.description, content);
    if (unlocked) {
      element("p", "Получено " + progressDate.format(new Date(unlocked.earned_at)), content).className = "award-status";
    } else if (metrics) {
      const current = Math.min(metrics[award.metric], award.target);
      const progress = element("progress", "", content);
      progress.max = award.target;
      progress.value = current;
      progress.setAttribute("aria-label", award.name);
      element("p", current + " из " + award.target, content).className = "award-status";
    }
  }
}

async function loadProgress() {
  const request = {};
  state.progressRequest = request;
  const status = byId("progress-status");
  const accountSession = state.accountSession;
  const catalogue = state.achievementCatalogue
    ? Promise.resolve(state.achievementCatalogue)
    : api("/achievements", { auth: false }).then(({ body }) => { state.achievementCatalogue = body; return body; });
  try {
    if (!accountSession) {
      const definitions = await catalogue;
      if (state.progressRequest !== request) return;
      renderAwards(definitions, [], null);
      status.textContent = "";
      return;
    }
    const [tree, history, awards, definitions] = await Promise.all([
      api("/users/me/tree"), api("/sorting-events"), api("/users/me/achievements"), catalogue,
    ]);
    if (state.progressRequest !== request || state.accountSession !== accountSession) return;
    const growth = tree.body;
    byId("stage").textContent = growth.stage_name;
    byId("plant").dataset.level = growth.level;
    byId("tree-progress").value = growth.progress_percent;
    byId("tree-progress").hidden = growth.next_stage_at === null;
    byId("tree-count").textContent = growth.next_stage_at === null
      ? "Дерево достигло взрослой стадии."
      : "До следующей стадии: " + (growth.next_stage_at - growth.sorting_count);
    byId("sorting-count").textContent = growth.sorting_count;
    byId("material-count").textContent = growth.distinct_materials;
    byId("tree-personal").hidden = false;

    const list = byId("history-list");
    list.replaceChildren();
    for (const item of history.body.items) {
      const row = element("div", "", list);
      row.className = "entry";
      element("strong", item.material_name, row);
      element("p", progressDate.format(new Date(item.created_at)), row);
    }
    if (!history.body.items.length) element("p", "Подтверждённых сортировок пока нет.", list);
    byId("history").hidden = false;
    renderAwards(definitions, awards.body, growth);
    status.textContent = "";
  } catch (error) {
    if (state.progressRequest === request) status.textContent = error.message;
  }
}

function showSection() {
  const destination = window.location.hash;
  const progressView = destination === "#progress" || destination === "#history";
  const sortingView = byId("sorting-view");
  const wasProgress = sortingView.hidden;
  sortingView.hidden = progressView;
  byId("progress").hidden = !progressView;
  for (const link of document.querySelectorAll("nav a")) {
    const current = link.hash === (progressView ? "#progress" : destination || "#sort");
    if (current) link.setAttribute("aria-current", "location");
    else link.removeAttribute("aria-current");
  }
  if (progressView) {
    loadProgress();
    if (destination === "#progress") window.scrollTo(0, 0);
  } else if (wasProgress) {
    requestAnimationFrame(() => {
      fitPointsMap();
      byId(destination.slice(1))?.scrollIntoView();
    });
  }
}

let pointsMap;
let mapMarkers;

function updatePointsMap(points, append) {
  const panel = byId("point-map-panel");
  const leaflet = window.L;
  if (!leaflet) return;
  if (!points.length && !append) {
    panel.hidden = true;
    mapMarkers?.clearLayers();
    return;
  }
  panel.hidden = false;
  if (!pointsMap) {
    pointsMap = leaflet.map("point-map", { scrollWheelZoom: false });
    pointsMap.attributionControl.setPrefix('<a href="https://leafletjs.com">Leaflet</a>');
    leaflet.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(pointsMap);
    mapMarkers = leaflet.featureGroup().addTo(pointsMap);
  }
  if (!append) mapMarkers.clearLayers();
  for (const point of points) {
    const isBin = point.point_type === "recycling_bin";
    const icon = leaflet.divIcon({
      className: isBin ? "map-marker map-marker-bin" : "map-marker",
      iconSize: [18, 18],
    });
    const details = document.createElement("div");
    element("strong", point.name, details);
    element("p", point.address, details);
    element("p", point.accepted_materials.map((material) => material.material_name).join(", "), details);
    sourceLink(details, "Данные о месте", point.source_url);
    leaflet.marker([point.latitude, point.longitude], { icon, title: point.name })
      .bindPopup(details).addTo(mapMarkers);
  }
  fitPointsMap();
}

function fitPointsMap() {
  if (!mapMarkers || byId("sorting-view").hidden) return;
  const bounds = mapMarkers.getBounds();
  if (bounds.isValid()) {
    pointsMap.invalidateSize();
    pointsMap.fitBounds(bounds, { maxZoom: 15, padding: [24, 24] });
  }
}

function searchParameters(coords) {
  const query = new URLSearchParams({ limit: "20" });
  const city = byId("city").value.trim();
  const material = byId("point-material").value;
  if (city) query.set("city", city);
  const type = byId("point-type").value;
  if (type) query.set("point_type", type);
  if (material.startsWith("category:")) query.set("category_code", material.split(":")[1]);
  else if (material) query.set("material_code", material);
  if (coords) {
    query.set("lat", coords.latitude);
    query.set("lon", coords.longitude);
  }
  return query;
}

async function findPoints(query, offset = 0) {
  const marker = {};
  state.pointRequest = marker;
  const status = byId("points-status");
  const list = byId("point-list");
  const more = byId("point-more");
  if (!offset) {
    list.replaceChildren();
    updatePointsMap([], false);
  }
  more.hidden = true;
  status.textContent = "Ищем пункты приёма…";
  try {
    const params = new URLSearchParams(query);
    params.set("offset", offset);
    const { body } = await api("/collection-points?" + params, { auth: false });
    if (state.pointRequest !== marker) return;
    state.pointQuery = query;
    state.pointOffset = offset + body.items.length;
    const filtered = ["city", "lat", "material_code", "category_code", "point_type"]
      .some((key) => query.has(key));
    if (body.total) status.textContent = "Найдено: " + body.total;
    else if (query.get("point_type") === "recycling_bin" &&
      (query.get("category_code") === "organic" ||
        ["food_scraps", "prepared_food_scraps", "liquid_food_scraps"].includes(query.get("material_code")))) {
      status.textContent = "По этим фильтрам контейнеров для пищевых отходов нет. Посмотрите пункты приёма органики.";
    } else if (filtered) status.textContent = "По этим фильтрам мест нет. Попробуйте изменить тип места, материал или город.";
    else status.textContent = "В каталог пока не добавлены пункты приёма.";
    updatePointsMap(body.items, Boolean(offset));
    for (const point of body.items) {
      const row = element("article", "", list);
      row.className = "entry";
      element("strong", point.name, row);
      const type = point.point_type === "recycling_bin" ? "Контейнер" : "Пункт приёма";
      element("p", type, row).className = "point-kind";
      element("p", point.city + " · " + point.address, row);
      if (point.distance_m != null) element("p", Math.round(point.distance_m) + " м", row);
      element("p", point.opening_hours, row);
      if (point.notes) element("p", point.notes, row);
      for (const material of point.accepted_materials) {
        const notes = material.notes ? " — " + material.notes : "";
        element("p", material.material_name + notes, row);
      }
      const map = new URL("https://www.openstreetmap.org/");
      map.searchParams.set("mlat", point.latitude);
      map.searchParams.set("mlon", point.longitude);
      map.hash = "map=17/" + point.latitude + "/" + point.longitude;
      const links = element("p", "", row);
      sourceLink(links, "Открыть на карте", map.href);
      links.append(" · ");
      sourceLink(links, "Источник", point.source_url);
      if (point.website) {
        links.append(" · ");
        sourceLink(links, "Сайт организаторов", point.website);
      }
    }
    more.hidden = !body.items.length || state.pointOffset >= body.total || state.pointOffset > 10000;
  } catch (error) {
    if (state.pointRequest !== marker) return;
    status.textContent = error.message;
    more.hidden = !offset;
  }
}

byId("point-form").onsubmit = (event) => {
  event.preventDefault();
  findPoints(searchParameters());
};
byId("point-more").onclick = () => findPoints(state.pointQuery, state.pointOffset);
byId("nearby").onclick = () => {
  const status = byId("points-status");
  if (!navigator.geolocation) {
    status.textContent = "Введите город для поиска.";
    return;
  }
  const marker = {};
  state.pointRequest = marker;
  status.textContent = "Запрашиваем местоположение…";
  navigator.geolocation.getCurrentPosition(
    ({ coords }) => { if (state.pointRequest === marker) findPoints(searchParameters(coords)); },
    () => { if (state.pointRequest === marker) status.textContent = "Местоположение недоступно. Введите город для поиска."; },
    { timeout: 10000 },
  );
};

window.addEventListener("hashchange", showSection);
showSection();
renderMaterials();
findPoints(searchParameters());
