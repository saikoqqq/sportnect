"use strict";

const $ = (selector, root = document) => root.querySelector(selector);
const main = $("#main");
const dialog = $("#dialog");
const sections = {
  find: ["search", "Найти игру", "Поиск"],
  create: ["plus", "Создать игру", "Создать"],
  profile: ["user", "Мой профиль"],
  my: ["calendar", "Мои игры"],
  applications: ["inbox", "Мои заявки", "Заявки"],
  archive: ["archive", "Архив игр"],
  settings: ["filter", "Настройки поиска"],
  blocks: ["lock", "Чёрный список"],
  help: ["question", "Задать вопрос"],
  moderation: ["shield", "Модерация"],
  menu: ["more", "Ещё"],
};
const mobileTabs = ["find", "my", "create", "applications", "menu"];
const iconShapes = {
  search: '<circle cx="10.5" cy="10.5" r="5.5"/><path d="m15 15 4.5 4.5"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  user: '<circle cx="12" cy="8" r="3.5"/><path d="M5 20v-1a7 7 0 0 1 14 0v1"/>',
  calendar: '<rect x="4" y="6" width="16" height="14" rx="2"/><path d="M8 4v4m8-4v4M4 11h16m-11 4h6"/>',
  inbox: '<path d="M4 13 7 5h10l3 8v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1z"/><path d="M4 13h5l1 2h4l1-2h5"/>',
  archive: '<rect x="4" y="4" width="16" height="5" rx="1"/><path d="M6 9v10h12V9m-8 4h4"/>',
  filter: '<path d="M4 7h16M4 12h16M4 17h16"/><path d="M8 5v4m8 1v4m-6 1v4"/>',
  lock: '<rect x="6" y="10" width="12" height="10" rx="2"/><path d="M9 10V7a3 3 0 0 1 6 0v3"/>',
  question: '<circle cx="12" cy="12" r="8"/><path d="M9.7 9a2.4 2.4 0 1 1 3.7 2c-.9.5-1.4 1-1.4 2m0 3h.01"/>',
  shield: '<path d="M12 3 5 6v5c0 4.4 3 7.6 7 10 4-2.4 7-5.6 7-10V6z"/><path d="m9 12 2 2 4-4"/>',
  more: '<path d="M5 12h.01m6.99 0h.01m6.99 0h.01" stroke-width="2.8"/>',
  bell: '<path d="M18 9a6 6 0 0 0-12 0c0 5-2 6.5-2 7h16c0-.5-2-2-2-7Zm-8 10a2 2 0 0 0 4 0"/>',
  court: '<rect x="4" y="5" width="16" height="14" rx="2"/><path d="M12 5v14M8 5v14m8-14v14"/>',
  chevron: '<path d="m10 6 6 6-6 6"/>',
  team: '<circle cx="9" cy="8" r="2.8"/><path d="M3 19v-1a6 6 0 0 1 12 0v1m1-13a2.8 2.8 0 0 1 0 5.5m1 2a4.5 4.5 0 0 1 4 4.5v1"/>',
  chat: '<path d="M5 5h14v10H9l-4 4zM8 9h8m-8 3h5"/>',
  levels: '<path d="M5 19V14m5 5v-9m5 9V6m4 13V4"/>',
  metro: '<rect x="6" y="3" width="12" height="15" rx="3"/><path d="M6 11h12M9 18l-2 3m8-3 2 3M9.5 14.5h.01m5 0h.01"/>',
  ball: '<circle cx="12" cy="12" r="8"/><path d="M12 4c-3 2-4 4-4 7m-3 5c3 0 5-1 7-4m5 6c.5-3-1-5-5-6m7-5c-3-1-5 .5-7 5"/>',
  star: '<path d="m12 3 2.7 5.5 6.1 1-4.4 4.3 1 6.2-5.4-2.9L6.6 20l1-6.2-4.4-4.3 6.1-1z"/>',
  flag: '<path d="M5 21V4m0 1c4-3 7 2 14-1v10c-7 3-10-2-14 1"/>',
  alert: '<path d="m12 4 9 16H3zM12 10v4m0 3h.01"/>',
  check: '<path d="m5 12 4.5 4.5L19 7"/>',
  close: '<path d="m6 6 12 12M18 6 6 18"/>',
  edit: '<path d="m5 15 10-10 4 4-10 10H5zm8-8 4 4"/>',
  trash: '<path d="M4 7h16M9 7V4h6v3m3 0-1 13H7L6 7m4 4v5m4-5v5"/>',
  send: '<path d="m3 4 18 8-18 8 3-8zm3 8h15"/>',
  guide: '<path d="M4 5h6l2 2 2-2h6v13h-6l-2 2-2-2H4zm8 2v13"/>',
};
const actionIcons = {
  participants: "team", chat: "chat", requests: "inbox", apply: "send",
  "edit-menu": "edit", cancel: "close", delete: "trash", review: "star",
  "level-help": "guide", accept: "check", reject: "close",
  "moderate-approve": "check", "moderate-reject": "close",
};
const statuses = {
  active: "Опубликована", pending: "На модерации", rejected: "Отклонена",
  cancelled: "Отменена", archived: "В архиве", approved: "Подтверждён",
};
const applicationStatuses = { pending: "Ожидает решения", accepted: "Принята", rejected: "Отклонена" };
const zone = "Europe/Moscow";
const longDate = new Intl.DateTimeFormat("ru-RU", { timeZone: zone, weekday: "short", day: "numeric", month: "long" });
const shortDate = new Intl.DateTimeFormat("ru-RU", { timeZone: zone, day: "numeric", month: "short" });
const clock = new Intl.DateTimeFormat("ru-RU", { timeZone: zone, hour: "2-digit", minute: "2-digit" });
const inputDate = new Intl.DateTimeFormat("sv-SE", { timeZone: zone });
const webDemo = Boolean($('meta[name="sportnect-demo"]'));
let account = Number(sessionStorage.getItem("sportnect-preview-account")) || 101;
let sport = sessionStorage.getItem("sportnect-sport") === "beach" ? "beach" : "classic";
let state = null;
let route = "find";
let context = {};
let selected = { my: 0, archive: 0, applications: 0 };
let draft = null;
let chatCursor = 0;
let toastTimer;
let refreshingChat = false;
let submitting = false;

function escape(value) {
  return String(value ?? "").replace(/[&<>"']/g, char => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[char]);
}

async function api(path, data) {
  const headers = { "X-Preview-Account": String(account) };
  const options = { headers };
  if (data !== undefined) {
    headers["Content-Type"] = "application/json";
    options.method = "POST";
    options.body = JSON.stringify(data);
  }
  const response = await fetch(`${webDemo ? "/demo" : ""}/api/${path}`, options);
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.error || "Не удалось выполнить действие.");
  return payload;
}

function toast(message) {
  if (!message) return;
  const output = $("#toast");
  output.textContent = message;
  output.hidden = false;
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => { output.hidden = true; }, 3800);
}

function button(label, action, id = "", style = "", attributes = "") {
  const symbol = actionIcons[action];
  return `<button type="button" class="button ${style}" data-action="${action}" data-id="${escape(id)}" ${attributes}>${symbol ? icon(symbol) : ""}${escape(label)}</button>`;
}

function icon(name) {
  return `<svg aria-hidden="true" class="icon" viewBox="0 0 24 24" fill="none"
    stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">${iconShapes[name]}</svg>`;
}

function navButton(key, mobile = false) {
  const [symbol, label, short = label] = sections[key];
  const active = ["game", "participants"].includes(route) ? "find" : route === "requests" ? "my" : route;
  const current = active === key || (mobile && key === "menu" && ![...mobileTabs, "profile", "register"].includes(active));
  return `<button type="button" data-route="${key}" ${current ? 'aria-current="page"' : ""}>
    <span class="nav-icon">${icon(symbol)}</span><span>${mobile ? short : label}</span></button>`;
}

function showUnread(count) {
  const notifications = $("#notifications");
  notifications.hidden = false;
  notifications.setAttribute("aria-label", count ? `Уведомления · ${count} новых` : "Уведомления");
  notifications.innerHTML = icon("bell") + (count ? `<span class="notice-dot" aria-hidden="true"></span>` : "");
}

function nav() {
  const primary = ["find", "create", "profile", "my", "applications", "archive"];
  const secondary = ["settings", "blocks", "help"];
  if (state.moderator) secondary.push("moderation");
  const items = `<nav class="nav" aria-label="Разделы">${primary.map(key => navButton(key)).join("")}
    <hr class="nav-rule">${secondary.map(key => navButton(key)).join("")}</nav>`;
  $("#sidebar").innerHTML = items + (webDemo ? '<p class="sandbox-note">Демонстрационная версия</p>' : '<p class="sandbox-note">Локальная версия</p>');
  $("#tabbar").innerHTML = mobileTabs.map(key => navButton(key, true)).join("");
  const { name } = state.viewer;
  const accountButton = $("#account");
  accountButton.hidden = false;
  accountButton.dataset.action = webDemo ? "profile" : "accounts";
  accountButton.setAttribute("aria-label", webDemo ? "Мой профиль" : "Сменить тестовый аккаунт");
  accountButton.innerHTML = `${avatar(state.profile || { name })}<span class="account-text">
    <span>${escape(state.profile?.name || name)}</span><small>Тестовый аккаунт</small></span>`;
  showUnread(state.notices.filter(entry => !entry.seen).length);
  const more = ["profile", "archive", ...secondary];
  return `<nav class="nav" aria-label="Остальные разделы">${more.map(key => navButton(key)).join("")}</nav>`;
}

function avatar(person, large = false) {
  const image = photoImage(person.photo_file_id);
  const name = person.name || person.username || "Игрок";
  const initials = name.trim().split(/\s+/).slice(0, 2).map(word => word[0]).join("").toUpperCase();
  return `<span class="avatar${large ? " large" : ""}">${escape(initials)}${image}</span>`;
}

function safePhoto(source) {
  return /^data:image\/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+$/.test(source || "") ? source : "";
}

function photoImage(source, alt = "") {
  const inline = safePhoto(source);
  return inline ? `<img src="${inline}" alt="${escape(alt)}">` : "";
}

function timeValue(value) {
  return new Date(value.replace(" ", "T") + "Z");
}

function dateText(game) {
  if (!game.starts_at || !game.ends_at) return "Не указаны";
  const start = timeValue(game.starts_at);
  const end = timeValue(game.ends_at);
  return `${longDate.format(start)} · ${clock.format(start)}–${clock.format(end)}`;
}

function fact(symbol, label, value) {
  return `<div class="fact"><span class="fact-icon" aria-hidden="true">${icon(symbol)}</span>
    <div><dt>${escape(label)}</dt><dd>${escape(value)}</dd></div></div>`;
}

function pageHeader(title, detail = "", action = "") {
  return `<header class="page-head"><div>
    <h1>${escape(title)}</h1>${detail ? `<p>${escape(detail)}</p>` : ""}</div>${action}</header>`;
}

function empty(title, detail = "", action = "") {
  return `<section class="panel empty"><h2>${escape(title)}</h2>${detail ? `<p>${escape(detail)}</p>` : ""}
    ${action ? `<div class="actions">${action}</div>` : ""}</section>`;
}

function sportTabs() {
  return `<div class="sports sport-picker" role="group" aria-label="Вид волейбола">${Object.entries(state.sports).map(([key, label]) =>
    `<button type="button" data-action="sport" data-id="${key}" aria-pressed="${key === sport}">${escape(label)}</button>`).join("")}</div>`;
}

function gameCard(game, actions = "", mode = "find") {
  const image = photoImage(game.photo_file_id, "Фото площадки");
  const availability = game.open_spots ? `Свободных мест · ${game.open_spots}` : "Нет свободных мест";
  const reason = game.cancellation_reason || game.moderation_reason;
  return `<article class="game-card">
    <figure class="game-cover volleyball">
      ${image}${icon("court")}
      <span class="pill">${icon("ball")} ${escape(state.sports[game.sport])}</span>
      <figcaption><h2>${escape(game.address)}</h2></figcaption>
    </figure>
    <div class="game-body">
      <div class="game-status">
        ${game.status !== "active" || mode === "my" ? `<span class="pill">${statuses[game.status] || "Игра"}</span>` : ""}
        ${game.status === "active" ? `<span class="pill available">${availability}</span>` : ""}
        <span class="pill">Участников · ${game.participant_count}</span>
      </div>
      <dl class="facts">
        ${fact("calendar", "Дата и время (МСК)", dateText(game))}
        ${fact("metro", "Метро", game.metro)}
        ${fact("levels", "Уровни", game.levels.join(", "))}
        ${fact("user", "Организатор", [game.creator_name, game.creator_username && "@" + game.creator_username].filter(Boolean).join(" · "))}
      </dl>
      <p class="description"><strong>Описание</strong>${escape(game.description || "Не указано")}</p>
      ${reason ? `<p class="description"><strong>Причина</strong>${escape(reason)}</p>` : ""}
      ${actions}
    </div></article>`;
}

function gameButtons(game, waiting = false) {
  const id = game.id;
  const owner = game.creator_tg_id === account;
  const participantList = button("Посмотреть участников", "participants", id);
  const chat = game.chat ? button("Чат события", "chat", id, "primary") : "";
  if (game.status === "archived") {
    return `<div class="actions">${participantList}${game.joined ? button("Оставить отзыв", "review", id) : ""}</div>`;
  }
  if (owner) {
    const open = ["active", "pending"].includes(game.status);
    return `<div class="actions">
      ${button(`Посмотреть заявки (${game.pending_count})`, "requests", id, "primary")}
      ${participantList}${chat}
      ${open ? button("Изменить", "edit-menu", id) + button("Отменить", "cancel", id, "danger") : ""}
      ${button("Удалить игру", "delete", id, "danger")}
    </div>`;
  }
  if (game.status !== "active") return "";
  let apply;
  if (game.joined) apply = `<span class="pill available">${icon("check")} Ты в составе</span>`;
  else if (game.application_status === "pending") apply = `<span class="pill">${icon("check")} Заявка отправлена</span>`;
  else if (waiting) apply = '<span class="pill">Ты в листе ожидания</span>';
  else if (!game.open_spots) apply = button("Встать в лист ожидания", "waitlist", id, "primary wide");
  else if (!game.can_apply) apply = button("Профиль для участия", "sport-profile", game.sport, "wide");
  else apply = button("Подать заявку", "apply", id, "primary wide");
  return `<div class="actions">${apply}${participantList}${chat}
    ${game.joined ? button("Выйти из игры", "leave", id, "danger") : ""}</div>
    <button class="text-button" data-action="report-game" data-id="${id}">Пожаловаться на игру</button>`;
}

function pager(group, count, index) {
  if (count < 2) return "";
  return `<nav class="pagination" aria-label="Перелистывание">
    ${button("Назад", "page", group, "", index === 0 ? "disabled" : 'data-delta="-1"')}
    <span>${index + 1} из ${count}</span>
    ${button("Дальше", "page", group, "", index === count - 1 ? "disabled" : 'data-delta="1"')}
  </nav>`;
}

function gameCollection(group) {
  const games = state[group];
  const index = selected[group] = Math.min(selected[group], Math.max(0, games.length - 1));
  const game = games[index];
  const title = sections[group][1];
  return pageHeader(title) + `<div class="narrow">${game ? gameCard(game, gameButtons(game), group) + pager(group, games.length, index)
    : empty(group === "my" ? "У тебя пока нет созданных игр" : "Архив пока пуст", "",
      group === "my" ? button("Создать игру", "navigate", "create", "primary") : "")}</div>`;
}

function findPage() {
  const filter = `<button class="button filter-button" type="button" data-route="settings">${icon("filter")}Фильтры</button>`;
  const title = pageHeader(sections.find[1], "Москва", filter);
  const games = state.find;
  if (!games.length) return title + empty("Подходящих игр пока нет", "Можно посмотреть игры с другими фильтрами.");
  return title + `<ul class="game-list">${games.map(game => `<li>
    <button class="game-row" type="button" data-action="game" data-id="${game.id}">
      <span class="game-thumbnail" aria-hidden="true">${icon("court")}${photoImage(game.photo_file_id)}</span>
      <span class="game-overview">
        <strong>${escape(game.address)}</strong>
        <span class="game-metro">${escape(game.metro)}<span class="separator">·</span>${escape(dateText(game))}</span>
        <span class="game-slots">${game.open_spots ? `Свободных мест: ${game.open_spots}` : "Мест нет"}</span>
      </span>
      <span class="game-detail" aria-hidden="true">Детали ${icon("chevron")}</span>
    </button>
  </li>`).join("")}</ul>`;
}

function personCard(person, game = 0) {
  const nickname = person.username ? "@" + person.username : "";
  if (!person.name) return `<section class="panel"><div class="identity">${avatar(person, true)}
    <div><h2>${escape(nickname || "Игрок")}</h2><p>Анкеты нет</p></div></div></section>`;
  return `<section class="panel"><div class="identity">${avatar(person, true)}
    <div><h2>${escape(person.name)}</h2>
    ${person.sport ? `<p class="profile-sport">${escape(state.sports[person.sport])}</p>` : ""}
    <p>${escape(nickname || "Ник не указан")}</p>
    </div></div>
    <dl class="facts profile-details">
      ${fact("levels", "Уровень", person.level || "Не указан")}
      ${fact("metro", "Метро", person.metro || "Не указано")}
      ${fact("calendar", "Возраст", person.age || "Не указан")}
      ${webDemo && person.demo_rating ? fact("levels", "Соответствие уровню игры", person.demo_rating.skill ? person.demo_rating.skill + " / 5" : "Пока нет оценок") + fact("team", "Комфорт общения", person.demo_rating.personal ? person.demo_rating.personal + " / 5" : "Пока нет оценок") : ""}
      ${!webDemo && person.rating ? fact("star", "Рейтинг", person.rating.average ? `${person.rating.average} · отзывов: ${person.rating.reviews}` : "Пока нет отзывов") : ""}
      ${person.rating ? fact("flag", "Завершено игр", person.rating.games) : ""}
    </dl>
    ${person.about ? `<p class="description"><strong>О себе</strong>${escape(person.about)}</p>` : ""}
    ${person.moderation_reason ? `<p class="description"><strong>Причина отклонения</strong>${escape(person.moderation_reason)}</p>` : ""}
    ${game && person.tg_id && person.tg_id !== account ? `<div class="actions">
      ${button("Пожаловаться", "report-user", person.tg_id, "", `data-game="${game}"`)}
      ${button("Заблокировать", "block", person.tg_id, "danger")}</div>` : ""}
  </section>`;
}

function profilePage() {
  const person = state.profile;
  if (!person) return pageHeader("Мой профиль") + empty("Анкета ещё не создана",
    "Для заявок и создания игр нужна анкета по этому виду волейбола.",
    button("Создать анкету", "register", "", "primary") + button("Описание уровней", "level-help"));
  return pageHeader("Мой профиль", statuses[person.moderation_status])
    + `<div class="narrow">${personCard(person)}<div class="actions">
    ${button("Описание уровней", "level-help")}
    ${person.moderation_status === "rejected" ? button("Заполнить заново", "register", "", "primary") : ""}</div></div>`;
}

function applicationsPage() {
  const list = state.applications;
  const index = selected.applications = Math.min(selected.applications, Math.max(0, list.length - 1));
  const entry = list[index];
  if (!entry) return pageHeader("Мои заявки") + empty("Ты пока не подавал заявки",
    "", button("Найти игру", "navigate", "find", "primary"));
  const relatedNotice = state.notices.find(item => item.game_id === entry.game_id && item.message.startsWith("Заявка отклонена."));
  return pageHeader("Мои заявки") + `<div class="narrow"><section class="panel stack">
    <div><span class="pill">${applicationStatuses[entry.status]}</span></div>
    <h2>${escape(entry.address)}</h2><dl class="facts">
    ${fact("calendar", "Дата и время", dateText(entry))}${fact("metro", "Метро", entry.metro)}
    ${fact("user", "Организатор", entry.creator_name)}${fact("ball", "Статус игры", statuses[entry.game_status])}</dl>
    ${entry.status === "rejected" && relatedNotice ? `<p class="muted">${escape(relatedNotice.message)}</p>` : ""}
    <div class="actions">${entry.game_status === "active" || (entry.status === "accepted" && entry.game_status === "archived")
      ? button("Открыть игру", "game", entry.game_id, "primary") : ""}
    ${entry.status === "accepted" && entry.game_status === "active" ? button("Чат события", "chat", entry.game_id) : ""}</div>
    </section>${pager("applications", list.length, index)}</div>`;
}

function reviewScale(name, label) {
  return `<label>${label}<select name="${name}" required><option value="" selected disabled>Выбери оценку</option>
    ${choices([[1,"1 — совсем нет"],[2,"2"],[3,"3"],[4,"4"],[5,"5 — полностью"]], "")}</select></label>`;
}

function choices(options, selectedValue) {
  return options.map(([key, label]) => `<option value="${escape(key)}" ${String(key) === String(selectedValue) ? "selected" : ""}>${escape(label)}</option>`).join("");
}

function settingsPage() {
  const p = state.preferences;
  return pageHeader("Настройки поиска") + `<section class="panel narrow"><form id="preferences" class="form">
    <label>Подбирать игры<select name="filter_mode">${choices([["all", "Все игры"], ["metro", "Моё метро"],
      ["level", "Мой уровень"], ["both", "Метро + уровень"]], p.filter_mode)}</select></label>
    <label>Дата<select name="date_filter">${choices([["any", "Любая дата"], ["today", "Сегодня"], ["tomorrow", "Завтра"]], p.date_filter)}</select></label>
    <label>Свободных мест<select name="min_spots">${choices([[1,"От 1"],[2,"От 2"],[3,"От 3"]], p.min_spots)}</select></label>
    <label class="toggle"><input type="checkbox" name="auto_match" ${p.auto_match ? "checked" : ""}> Уведомлять о подходящих играх</label>
    <div class="actions"><button class="button primary">Сохранить</button>${button("К поиску игр", "navigate", "find")}</div>
  </form></section>`;
}

function blocksPage() {
  return pageHeader("Чёрный список") + (state.blocks.length
    ? '<div class="stack narrow">' + state.blocks.map(person => `<div class="row">
      <div><strong>${escape(person.name || "Игрок")}</strong><p class="muted">${person.username ? "@" + escape(person.username) : "Ник не указан"}</p></div>
      ${button("Разблокировать", "unblock", person.tg_id)}</div>`).join("") + "</div>"
    : empty("Чёрный список пуст"));
}

function questionPage() {
  return pageHeader("Задать вопрос") + `<section class="panel narrow"><form class="form" id="question">
    <label>Сообщение модераторам<textarea name="text" rows="5" maxlength="1000" required></textarea></label>
    <div><button class="button primary">Отправить вопрос</button></div></form></section>`;
}

function noticePage() {
  return pageHeader("Уведомления") + (state.notices.length
    ? '<div class="stack narrow">' + state.notices.map(entry => `<section class="panel">
      <p>${escape(entry.message)}</p>
      ${entry.kind === "attendance" && entry.attendance_status === "pending" ? `<div class="actions">
        ${button("Приду", "attendance", entry.game_id, "primary", 'data-status="confirmed"')}
        ${button("Не смогу", "attendance", entry.game_id, "", 'data-status="declined"')}</div>` : ""}
      </section>`).join("") + "</div>" : empty("Уведомлений пока нет"));
}

const gameSteps = [
  ["schedule", "Когда состоится игра?"],
  ["initial", "Сколько вас уже есть?"],
  ["teammates", "Кто уже с тобой?"],
  ["spots", "Сколько игроков не хватает?"],
  ["metro", "Ближайшее метро"],
  ["levels", "Подходящие уровни"],
  ["address", "Где состоится игра?"],
  ["description", "Описание игры"],
  ["photo", "Фото площадки"],
  ["preview", "Проверь карточку"],
];
const profileSteps = [
  ["name", "Как тебя зовут?"], ["age", "Сколько тебе лет?"], ["level", "Твой уровень игры"],
  ["metro", "Ближайшее метро"], ["photo", "Твоя фотография"], ["about", "Расскажи о себе"],
];

function formField(label, name, type, value = "", attrs = "") {
  return `<label>${escape(label)}<input type="${type}" name="${name}" value="${escape(value)}" ${attrs}></label>`;
}

function dateFields(data) {
  return formField("Дата (МСК)", "day", "date", data.day, `required min="${inputDate.format(new Date())}"`)
    + '<div class="field-grid">' + formField("Начало", "start", "time", data.start, "required")
    + formField("Окончание", "end", "time", data.end, "required") + "</div>";
}

function levelFields(data, multiple) {
  return `<div class="checks">${state.levels.map(level => `<label>
    <input name="${multiple ? "levels" : "level"}" value="${level}" type="${multiple ? "checkbox" : "radio"}"
      ${(multiple ? data.levels?.includes(level) : data.level === level) ? "checked" : ""} ${multiple ? "" : "required"}>
      ${level}</label>`).join("")}</div><div>${button("Описание уровней", "level-help")}</div>`;
}

function demoPortrait() {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 192;
  const pen = canvas.getContext("2d");
  pen.fillStyle = "#23445c";
  pen.fillRect(0, 0, 192, 192);
  pen.fillStyle = "#95cfff";
  for (const [y, radius] of [[72, 32], [185, 66]]) {
    pen.beginPath();
    pen.arc(96, y, radius, 0, 2 * Math.PI);
    pen.fill();
  }
  return canvas.toDataURL("image/png");
}

function stepFields(step, data) {
  if (step === "schedule") return dateFields(data);
  if (step === "initial") return formField("Участников, включая тебя", "initial_players", "number", data.initial_players ?? 1, 'required min="1" max="100"');
  if (step === "spots") return formField("Свободные места", "open_spots", "number", data.open_spots ?? "", 'required min="1" max="100"');
  if (step === "teammates") return `<label>Ники<textarea name="teammates" rows="3" maxlength="3400" required>${escape(data.teammates)}</textarea>
    <span class="field-help">Укажи ${data.initial_players - 1} уникальных ников через пробел или запятую.</span></label>`;
  if (step === "metro") return formField("Начни вводить название станции", "metro", "text", data.metro, 'required autocomplete="off" data-metro aria-controls="metro-results"')
    + '<div id="metro-results" class="metro-suggestions" aria-live="polite"></div>';
  if (step === "levels" || step === "level") return levelFields(data, step === "levels");
  if (step === "address") return formField("Адрес", "address", "text", data.address, 'required maxlength="150"');
  if (step === "name") return formField("Имя", "name", "text", data.name, 'required maxlength="30"');
  if (step === "age") return formField("Возраст", "age", "number", data.age ?? "", 'required min="10" max="99"');
  if (step === "photo") return `<label>${webDemo ? "Для показа можно оставить демофото или выбрать своё" : "Загрузи фотографию"}<input type="file" accept="image/jpeg,image/png,image/webp" name="photo" ${data.photo || webDemo ? "" : "required"}>
    ${data.photo ? '<span class="field-help">Фото уже выбрано. Можно загрузить другое.</span>' : ""}</label>`;
  if (step === "preview") return "";
  return `<label>${step === "description" ? "Описание" : "О себе"}<textarea name="${step}" rows="4" maxlength="1000" required>${escape(data[step])}</textarea></label>`;
}

function wizardPage(kind) {
  const isGame = kind === "create";
  if (isGame && state.profile?.moderation_status !== "approved") {
    return pageHeader("Создать игру") + empty("Нужна подтверждённая анкета",
      "Модератор проверяет анкету отдельно для каждого вида волейбола.",
      button("Мой профиль", "navigate", "profile", "primary"));
  }
  if (!draft || draft.kind !== kind) draft = { kind, step: 0, data: {} };
  const steps = isGame ? gameSteps.filter(([key]) => key !== "teammates" || draft.data.initial_players > 1) : profileSteps;
  const [step, title] = steps[draft.step];
  const data = draft.data;
  const last = draft.step === steps.length - 1;
  const preview = step === "preview" ? gameCard({
    ...data, id: 0, sport, status: "pending", photo_file_id: data.photo, participant_count: data.initial_players,
    creator_name: state.profile.name, creator_username: state.profile.username,
    starts_at: new Date(`${data.day}T${data.start}:00+03:00`).toISOString().slice(0, 19).replace("T", " "),
    ends_at: new Date(`${data.day}T${data.end}:00+03:00`).toISOString().slice(0, 19).replace("T", " "),
  }) : "";
  return pageHeader(isGame ? "Создать игру" : "Создать профиль") + `<div class="narrow stack">
    <section class="panel">
      <p class="step">Шаг ${draft.step + 1} из ${steps.length}</p>
      <progress max="${steps.length}" value="${draft.step + 1}" aria-label="Этап заполнения"></progress>
      <h2>${escape(title)}</h2>
      <form id="wizard" class="form" data-step="${step}" data-last="${last}">
        ${stepFields(step, data)}
        <div class="error" role="alert" hidden></div>
        <div class="actions">
          <button class="button primary">${last || step === "levels" ? icon("check") : ""}${last ? (isGame ? "Создать игру" : "Отправить на проверку")
            : step === "levels" ? "Готово — продолжить" : "Продолжить"}</button>
          ${draft.step ? button("Вернуться назад", "wizard-back") : ""}
          ${button("Отменить", "wizard-cancel", "", "quiet")}
        </div>
      </form>
    </section>${preview}</div>`;
}

function moderationPage() {
  if (!state.moderator) return pageHeader("Модерация") + empty("Раздел доступен модератору");
  const groups = [["questions", "Вопросы", "question"], ["profiles", "Новые профили", "team"],
    ["games", "Новые игры", "ball"], ["complaints", "Жалобы", "alert"]];
  const active = context.group || "questions";
  const entries = context.queue?.[active] || [];
  const item = entries[0];
  const id = item ? item.id || item.tg_id : 0;
  const sportAttribute = item?.sport ? `data-sport="${escape(item.sport)}"` : "";
  const approve = button("Подтвердить", "moderate-approve", id, "primary", sportAttribute);
  const reject = button("Отклонить", "moderate-reject", id, "danger", sportAttribute);
  let body;
  if (!item) body = empty("Новых сообщений нет");
  else if (active === "games") body = gameCard(item, `<div class="actions">${approve}${reject}</div>`, "my");
  else if (active === "profiles") body = personCard(item) + `<div class="actions">${approve}${reject}</div>`;
  else body = `<section class="panel stack"><h2>${active === "questions" ? "Вопрос" : "Жалоба"}</h2>
    <p>${item.username || item.reporter_username ? "@" + escape(item.username || item.reporter_username) : "Ник не указан"}</p>
    ${item.game_id ? `<p>Игра № ${item.game_id}</p>` : ""}
    <p class="description">${escape(item.question || item.reason)}</p>
    <div>${button("Отметить просмотренным", "moderate-approve", id, "primary")}</div></section>`;
  return pageHeader("Модерация") + `<div class="narrow"><div class="sports">${groups.map(([key, label, symbol]) =>
    `<button type="button" data-action="moderation-group" data-id="${key}" aria-pressed="${key === active}">${icon(symbol)}${label} · ${context.queue?.[key]?.length || 0}</button>`).join("")}</div>${body}</div>`;
}

function detailPage() {
  const details = context.details;
  const game = details.game;
  const id = game.id;
  const back = `<div class="backline">${button("К игре", "game", id, "quiet")}</div>`;
  if (route === "game") {
    const destination = game.creator_tg_id === account ? "my" : game.status === "archived" ? "archive" : "find";
    const label = destination === "my" ? "К моим играм" : destination === "archive" ? "В архив" : "К списку игр";
    return pageHeader("Карточка игры", "", button("← " + label, "navigate", destination, "quiet"))
      + `<div class="narrow">${gameCard(game, gameButtons(game, details.waiting))}</div>`;
  }
  if (route === "participants") {
    const people = details.participants;
    const index = Math.min(context.index || 0, Math.max(0, people.length - 1));
    return pageHeader("Участники") + `<div class="narrow">${back}${people[index] ? personCard(people[index], id)
      + pager("participants", people.length, index) : empty("Участников пока нет")}</div>`;
  }
  if (route === "requests") {
    const entry = details.pending[0];
    return pageHeader("Заявки на игру", `Ожидают решения · ${details.pending.length}`) + `<div class="narrow">${back}
      ${entry ? personCard({ ...entry, tg_id: entry.applicant_tg_id }) + `<div class="actions">
        ${button("Принять", "accept", entry.id, "primary")}${button("Отклонить", "reject", entry.id, "danger")}</div>`
      : empty("На эту игру пока нет новых заявок")}</div>`;
  }
  if (route === "review") {
    return pageHeader("Оставить отзыв") + `<div class="narrow">${back}
      ${details.reviewable.length ? `<div class="stack">${details.reviewable.map(person => `<div class="row">
        <div>${escape(person.name)}</div>${button("Оставить отзыв", "review-person", person.tg_id)}</div>`).join("")}</div>`
      : empty("Нет участников для отзыва")}</div>`;
  }
  return pageHeader("Чат события", `${game.address} · ${game.metro}`) + `<div class="narrow">${back}
    <section class="panel stack"><div id="messages" class="messages" role="log" aria-label="Сообщения события"></div>
    <form id="chat-form" class="chat-form"><input name="text" aria-label="Сообщение" placeholder="Напиши сообщение"
      maxlength="2000" autocomplete="off" required><button class="button primary">Отправить</button></form></section></div>`;
}

function render() {
  const menu = nav();
  if (route === "find") main.innerHTML = findPage();
  else if (["my", "archive"].includes(route)) main.innerHTML = gameCollection(route);
  else if (["create", "register"].includes(route)) main.innerHTML = wizardPage(route);
  else if (route === "profile") main.innerHTML = profilePage();
  else if (route === "applications") main.innerHTML = applicationsPage();
  else if (route === "settings") main.innerHTML = settingsPage();
  else if (route === "blocks") main.innerHTML = blocksPage();
  else if (route === "help") main.innerHTML = questionPage();
  else if (route === "notices") main.innerHTML = noticePage();
  else if (route === "moderation") main.innerHTML = moderationPage();
  else if (route === "menu") main.innerHTML = pageHeader("Ещё") + `<section class="panel">${menu}</section>`;
  else main.innerHTML = detailPage();
  if (["find", "my", "profile", "archive", "applications", "create", "register"].includes(route)) {
    $(".page-head", main).insertAdjacentHTML("afterend", sportTabs());
  }
}

async function go(next, gameId = 0) {
  const newContext = {};
  if (next === "notices") await api("seen", {});
  const nextState = await api(`state?sport=${sport}`);
  account = nextState.account;
  if (next === "moderation" && nextState.moderator) newContext.queue = await api("moderation");
  if (gameId) newContext.details = await api(`game?id=${gameId}`);
  if (next === "chat" && !newContext.details?.game.chat) throw new Error("Чат пока недоступен.");
  if (next === "requests" && newContext.details?.game.creator_tg_id !== account) throw new Error("Заявки доступны организатору.");
  if (next !== route) draft = null;
  route = next;
  context = newContext;
  state = nextState;
  render();
  window.scrollTo(0, 0);
  main.focus({ preventScroll: true });
  if (route === "chat") {
    chatCursor = 0;
    await refreshChat();
  }
}

function openDialog(title, body) {
  dialog.innerHTML = `<div class="dialog-heading"><h2 id="dialog-title">${escape(title)}</h2>
    ${button("Закрыть", "close", "", "quiet")}</div>${body}`;
  if (!dialog.open) dialog.showModal();
}

function confirmDialog(title, path, fields, payload, label = "Подтвердить") {
  openDialog(title, `<form id="action-form" class="form">${fields}
    <div class="error" role="alert" hidden></div><div class="actions"><button class="button primary">${escape(label)}</button></div>
  </form>`);
  $("#action-form").request = { path, payload };
}

function reasonField() {
  return '<label>Причина<textarea name="reason" rows="3" maxlength="1000" required></textarea></label>';
}

function showAccounts() {
  openDialog("Тестовые аккаунты", `<div class="stack">
    ${Object.entries(state.accounts).map(([id, [name, username]]) => `<div class="row">
      <div><strong>${escape(name)}</strong><p class="muted">@${escape(username)}</p></div>
      ${button(Number(id) === account ? "Текущий" : "Выбрать", "switch-account", id,
        Number(id) === account ? "" : "primary", Number(id) === account ? "disabled" : "")}</div>`).join("")}</div>`);
}

function normalize(name) {
  return name.trim().toLocaleLowerCase("ru").replaceAll("ё", "е");
}

function showStations(input) {
  const key = normalize(input.value);
  const output = $("#metro-results");
  if (!key || !output) { if (output) output.innerHTML = ""; return; }
  const matches = state.metro.filter(name => normalize(name).includes(key)).slice(0, 8);
  output.innerHTML = matches.length ? matches.map(name => button(name, "station", name)).join("")
    : '<span class="muted">Станция не найдена</span>';
}

async function photoValue(file) {
  if (!["image/jpeg", "image/png", "image/webp"].includes(file.type) || file.size > 15 * 1024 * 1024) {
    throw new Error("Выбери JPEG, PNG или WebP размером до 15 МБ.");
  }
  let bitmap;
  try { bitmap = await createImageBitmap(file); }
  catch { throw new Error("Не удалось открыть изображение."); }
  const scale = Math.min(1, 920 / Math.max(bitmap.width, bitmap.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.max(1, Math.round(bitmap.width * scale));
  canvas.height = Math.max(1, Math.round(bitmap.height * scale));
  canvas.getContext("2d").drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  bitmap.close();
  return canvas.toDataURL("image/jpeg", .77);
}

function scheduledInputs(data) {
  const start = timeValue(data.starts_at);
  const end = timeValue(data.ends_at);
  return { day: inputDate.format(start), start: clock.format(start), end: clock.format(end) };
}

async function wizardNext(form) {
  const values = new FormData(form);
  const { data, kind } = draft;
  const step = form.dataset.step;
  if (step === "levels") {
    const levels = values.getAll("levels");
    if (!levels.length) throw new Error("Выбери хотя бы один уровень.");
    data.levels = levels;
  } else if (step === "photo") {
    const file = values.get("photo");
    if (file?.size) data.photo = await photoValue(file);
    if (!data.photo && webDemo) data.photo = demoPortrait();
    if (!data.photo) throw new Error("Добавь фотографию.");
  } else if (step === "metro") {
    const name = state.metro.find(station => normalize(station) === normalize(values.get("metro")));
    if (!name) throw new Error("Выбери станцию из подсказок.");
    data.metro = name;
  } else if (step !== "preview") {
    for (const [key, raw] of values) data[key] = ["initial_players", "open_spots", "age"].includes(key) ? Number(raw) : raw.trim();
    if (step === "initial" && data.initial_players === 1) data.teammates = "";
    if (step === "teammates") {
      const names = data.teammates.toLowerCase().split(/[\s,;]+/).map(name => name.replace(/^@/, ""));
      if (new Set(names).size !== data.initial_players - 1 || names.some(name => !/^[a-z0-9_]{5,32}$/.test(name)
        || name === state.viewer.username?.toLowerCase())) throw new Error("Проверь число и формат Ников других игроков.");
    }
    if (step === "schedule" && (data.start === data.end || new Date(`${data.day}T${data.start}:00+03:00`) <= new Date())) {
      throw new Error("Укажи будущее время и разные значения начала и окончания.");
    }
    if (["name", "address", "description", "about"].includes(step) && !data[step]) throw new Error("Заполни поле.");
  }
  if (form.dataset.last === "true") {
    if (kind === "create") selected.my = 0;
    await mutate(kind === "create" ? "create" : "profile", { ...data, sport }, kind === "create" ? "my" : "profile");
  } else {
    draft.step++;
    render();
    $(".form input:not([type=checkbox]):not([type=radio]), .form textarea")?.focus();
  }
}

async function refreshChat() {
  const currentRoom = context.details?.game.id;
  const currentAccount = account;
  if (route !== "chat" || refreshingChat) return;
  refreshingChat = true;
  try {
    const rows = await api(`chat?id=${currentRoom}&after=${chatCursor}`);
    const container = $("#messages");
    if (!container || route !== "chat" || currentRoom !== context.details?.game.id || currentAccount !== account) return;
    if (chatCursor === 0 && !rows.length) container.innerHTML = '<p class="muted">Сообщений пока нет.</p>';
    if (chatCursor === 0 && rows.length) container.innerHTML = "";
    const follow = chatCursor === 0 || container.scrollHeight - container.scrollTop - container.clientHeight < 80;
    for (const message of rows) {
      container.insertAdjacentHTML("beforeend", `<div class="message${message.author_id === account ? " mine" : ""}">
        <small>${escape(message.name)} · ${clock.format(timeValue(message.created_at))}</small><p>${escape(message.message)}</p></div>`);
      chatCursor = message.id;
    }
    if (follow) container.scrollTop = container.scrollHeight;
  } catch (error) {
    if (route === "chat" && currentRoom === context.details?.game.id && currentAccount === account) {
      $("#messages").textContent = error.message;
      $("#chat-form").hidden = true;
    }
  } finally { refreshingChat = false; }
}

async function mutate(path, data, destination = route) {
  let game = ["game", "participants", "requests", "review"].includes(destination) ? context.details?.game.id : undefined;
  if (destination === "game" && !game) game = data.game;
  const previousGroup = context.group;
  const result = await api(path, data);
  dialog.close();
  await go(destination, game);
  if (destination === "moderation" && previousGroup) {
    context.group = previousGroup;
    render();
  }
  toast(result.message);
}

async function action(target) {
  const id = target.dataset.id;
  const number = Number(id);
  const game = context.details?.game.id;
  switch (target.dataset.action) {
    case "navigate": return go(id);
    case "sport":
    case "sport-profile": {
      if (!Object.hasOwn(state.sports, id)) return;
      const destination = target.dataset.action === "sport-profile" || route === "register" ? "profile" : route;
      if (id === sport) return destination === route ? undefined : go(destination);
      const previousSport = sport;
      sport = id;
      draft = null;
      selected = { my: 0, archive: 0, applications: 0 };
      try {
        await go(destination);
        sessionStorage.setItem("sportnect-sport", id);
      } catch (error) {
        sport = previousSport;
        throw error;
      }
      return;
    }
    case "profile": return go("profile");
    case "close": return dialog.close();
    case "accounts": return state.accounts ? showAccounts() : undefined;
    case "switch-account":
      if (!state.accounts) return;
      account = number;
      sessionStorage.setItem("sportnect-preview-account", account);
      dialog.close();
      selected = { my: 0, archive: 0, applications: 0 };
      draft = null;
      return go("find");
    case "notices": return go("notices");
    case "page":
      if (id === "participants") context.index = (context.index || 0) + Number(target.dataset.delta);
      else selected[id] += Number(target.dataset.delta);
      return render();
    case "game": case "participants": case "requests": case "chat": case "review":
      return go(target.dataset.action, number);
    case "register":
      return go("register");
    case "station":
      $("[data-metro]").value = id;
      $("#metro-results").innerHTML = "";
      return $("[data-metro]").focus();
    case "wizard-back": draft.step--; return render();
    case "wizard-cancel": draft = null; return go(route === "register" ? "profile" : "find");
    case "level-help": {
      const [title, ...paragraphs] = state.level_help.split("\n\n");
      return openDialog(title.replace(/^📖\s*/, ""), `<div class="level-guide">${paragraphs.map(paragraph =>
        paragraph.includes(" — ") && /^[🟢🟡🟠🔴⚫]/u.test(paragraph)
          ? `<h3>${escape(paragraph)}</h3>` : `<p>${escape(paragraph)}</p>`).join("")}</div>`);
    }
    case "apply": {
      const result = await api("apply", { game: number });
      await go("game", number);
      toast(result.message);
      return;
    }
    case "waitlist": return mutate("waitlist", { game: number });
    case "accept": return mutate("accept", { id: number }, "requests");
    case "reject": return confirmDialog("Отклонить заявку", "reject", reasonField(), { id: number }, "Отклонить заявку");
    case "delete": return confirmDialog("Удалить игру?", "delete", '<p>Игра и её заявки будут удалены.</p>', { game: number, destination: "my" }, "Удалить игру");
    case "cancel": return confirmDialog("Отменить игру", "cancel", reasonField(), { game: number, destination: "my" }, "Отменить игру");
    case "leave": return confirmDialog("Выйти из игры?", "leave", '<p>Твоё место освободится.</p>', { game: number, destination: "find" }, "Выйти");
    case "report-game": return confirmDialog("Пожаловаться на игру", "report", reasonField(), { game: number }, "Отправить");
    case "report-user": return confirmDialog("Пожаловаться на игрока", "report", reasonField(), { target: number, game: Number(target.dataset.game) }, "Отправить");
    case "block": return confirmDialog("Заблокировать игрока?", "block", "", { target: number }, "Заблокировать");
    case "unblock": return mutate("unblock", { target: number }, "blocks");
    case "attendance": return mutate("attendance", { game: number, status: target.dataset.status }, "notices");
    case "moderation-group": context.group = id; return render();
    case "moderate-approve": return mutate("moderate", { kind: context.group || "questions", decision: "approve", id: number, sport: target.dataset.sport });
    case "moderate-reject": return confirmDialog("Причина отклонения", "moderate", reasonField(),
      { kind: context.group, decision: "reject", id: number, sport: target.dataset.sport }, "Отклонить");
    case "review-person": return confirmDialog("Оценка игрока", "review",
      `${webDemo ? reviewScale("rating", "Насколько игрок подходил по уровню?") + reviewScale("personal_rating", "Насколько комфортно тебе было с этим человеком?") : `<label>Оценка<select name="rating">${choices([[5,"5"],[4,"4"],[3,"3"],[2,"2"],[1,"1"]], 5)}</select></label>`}
      <label>Комментарий<textarea name="text" maxlength="1000" rows="3"></textarea></label>`, { game, target: number }, "Сохранить отзыв");
    case "edit-menu": return openDialog("Что изменить?", `<div class="stack">${Object.entries({
      schedule: "Дата и время", address: "Адрес", description: "Описание", open_spots: "Свободные места", photo: "Фото площадки",
    }).map(([key, label]) => button(label, "edit-field", number, "", `data-field="${key}"`)).join("")}</div>`);
    case "edit-field": {
      const current = (await api(`game?id=${number}`)).game;
      const field = target.dataset.field;
      const inputs = {
        schedule: () => dateFields(current.starts_at && current.ends_at ? scheduledInputs(current) : {}),
        address: () => stepFields("address", current),
        description: () => stepFields("description", current),
        open_spots: () => formField("Свободные места", "open_spots", "number", current.open_spots, 'required min="0" max="100"'),
        photo: () => stepFields("photo", {}),
      };
      return confirmDialog(field === "photo" ? "Заменить фото площадки" : "Изменить игру",
        "edit", inputs[field](), { game: number, field, destination: "my" }, "Сохранить");
    }
    default: return undefined;
  }
}

document.addEventListener("click", async event => {
  const target = event.target.closest("button[data-action], button[data-route]");
  if (!target || target.disabled) return;
  try {
    if (target.dataset.route) await go(target.dataset.route);
    else await action(target);
  } catch (error) { toast(error.message); }
});

document.addEventListener("input", event => {
  if (event.target.matches("[data-metro]")) showStations(event.target);
});

document.addEventListener("submit", async event => {
  event.preventDefault();
  const form = event.target;
  if (submitting) return;
  submitting = true;
  const submit = event.submitter;
  if (submit) submit.disabled = true;
  try {
    const values = Object.fromEntries(new FormData(form));
    for (const key of ["rating", "personal_rating", "min_spots", "open_spots"]) {
      if (key in values) values[key] = Number(values[key]);
    }
    if (form.id === "wizard") await wizardNext(form);
    if (form.id === "preferences") await mutate("preferences", { ...values, auto_match: values.auto_match === "on" }, "find");
    if (form.id === "question") {
      await mutate("question", values);
      form.reset();
    }
    if (form.id === "action-form") {
      const { destination, ...payload } = form.request.payload;
      if (payload.field === "photo") {
        if (!values.photo?.size) throw new Error("Добавь фотографию.");
        values.photo = await photoValue(values.photo);
      }
      await mutate(form.request.path, { ...payload, ...values }, destination);
    }
    if (form.id === "chat-form") {
      await api("chat", { game: context.details.game.id, text: values.text });
      form.reset();
      form.elements.text.focus();
      await refreshChat();
    }
  } catch (error) {
    const output = $(".error", form);
    if (output) { output.textContent = error.message; output.hidden = false; }
    else toast(error.message);
  } finally {
    if (submit) submit.disabled = false;
    submitting = false;
  }
});

window.setInterval(() => {
  if (route === "chat" && !document.hidden) refreshChat();
}, 1800);

window.setInterval(async () => {
  if (document.hidden || !state) return;
  const current = account;
  try {
    const { count } = await api("unread");
    if (current === account) showUnread(count);
  } catch {
    // Keep the last known count while the local server is unavailable.
  }
}, 15000);

go(webDemo ? "profile" : "find").catch(error => {
  $("#account").hidden = true;
  $("#notifications").hidden = true;
  main.innerHTML = empty("Не удалось открыть Sportnects", error.message);
});
