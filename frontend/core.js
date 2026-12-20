export const $ = (s) => document.querySelector(s);
export const esc = (v) =>
  String(v ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const amount = new Intl.NumberFormat("ru-BY", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});
export function money(value, currency = "BYN") {
  if (Number(value) === 0) return "Бесплатно";
  const sign = currency === "BYN"
    ? '<span class="byn" role="img" aria-label="BYN" title="Белорусский рубль"></span>'
    : "₽";
  return `<span class="money">${amount.format(value)}&nbsp;${sign}</span>`;
}
export const btn = (title, action, id = "", cls = "") =>
  `<button class="${cls}" data-action="${action}" data-id="${id}">${title}</button>`;
export const link = (name, url, cls = "") =>
  `<a class="${cls}" href="#${esc(url)}">${name}</a>`;
export const empty = (text, action = "") =>
  `<div class="empty"><p>${esc(text)}</p>${action}</div>`;
export const field = (title, name, value = "", attr = "required") =>
  `<label>${title}<input name="${name}" value="${esc(value)}" ${attr}></label>`;
export const options = (pairs, v) =>
  pairs
    .map(
      ([k, label]) =>
        `<option value="${esc(k)}" ${String(k) === String(v) ? "selected" : ""}>${esc(label)}</option>`,
    )
    .join("");
export function pager(name, page, more) {
  return `<div class="actions center">${page > 1 ? link("← Назад", name + (page - 1), "button") : ""}${more || page > 1 ? "Страница " + page : ""}${more ? link("Далее →", name + (page + 1), "button") : ""}</div>`;
}
const paths = {
  search: "M20 20l-5-5 M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0",
  heart: "M12 21 3.5 12C-3 4 7 0 12 7c5-7 15-3 8.5 5Z",
  bag: "M4 8h16l1 13H3Z M8 9V6a4 4 0 0 1 8 0v3",
  person: "M4 21c0-9 16-9 16 0M16 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0",
  arrow: "M3 12h17m-7-7 7 7-7 7",
};
export const icon = (name, filled = false) =>
  `<svg aria-hidden="true" viewBox="0 0 24 24" fill="${filled ? "currentColor" : "none"}" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[name]}"/></svg>`;
let timer;
export function notify(msg) {
  const el = $("#notice");
  el.textContent = msg;
  clearTimeout(timer);
  timer = setTimeout(() => (el.textContent = ""), 4400);
}
export function modal(html) {
  $("#modal").innerHTML = html + '<p class="error" role="alert"></p>';
  $("dialog").showModal();
}
export const actions = {},
  forms = {},
  pages = {};
export const state = { user: null };
let token, refreshing;
async function renew() {
  const r = await fetch("/api/v1/auth/refresh", {
    method: "POST",
    headers: { "X-CSRF-Protection": "1" },
  });
  if (!r.ok) {
    if (r.status !== 401) throw new Error("Не удалось обновить сеанс");
    forget();
    return false;
  }
  token = (await r.json()).access_token;
  return true;
}
function refresh() {
  if (!refreshing) refreshing = renew().finally(() => (refreshing = null));
  return refreshing;
}
function forget() {
  token = null;
  state.user = null;
  localStorage.removeItem("gs-session");
}
export async function restore() {
  if (localStorage.getItem("gs-session") && (await refresh()))
    state.user = await api("/users/me");
}
export async function login(username, password) {
  const result = await api("/auth/login", "POST", { username, password });
  token = result.access_token;
  localStorage.setItem("gs-session", "1");
  state.user = await api("/users/me");
}
export async function logout() {
  await api("/auth/logout", "POST");
  forget();
}
const messages = {
  400: "Проверьте данные",
  401: "Войдите в аккаунт заново",
  403: "Недостаточно прав для этого действия",
  404: "Объект не найден",
  409: "Действие невозможно в текущем состоянии",
  413: "Файл слишком большой",
  415: "Неподдерживаемый формат файла",
  422: "Проверьте значения полей",
  429: "Слишком много попыток. Попробуйте позже",
  503: "Сервис временно недоступен",
};
export async function api(path, method = "GET", body, again = true) {
  const auth = path.startsWith("/auth/"),
    sent = token;
  const headers = {};
  if (!auth && token) headers.Authorization = "Bearer " + token;
  if (path === "/auth/logout") headers["X-CSRF-Protection"] = "1";
  if (body && !(body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }
  const res = await fetch("/api/v1" + path, {
    method,
    headers,
    body: headers["Content-Type"] ? JSON.stringify(body) : body,
  });
  if (res.status === 401 && !auth && sent && again) {
    // Parallel requests can fail with the same expired token. Rotate only once.
    if ((token && token !== sent) || (await refresh()))
      return api(path, method, body, false);
  }
  if (!res.ok) {
    const detail = (await res.json().catch(() => ({}))).detail;
    let message = messages[res.status] || "Ошибка сервера";
    if (path === "/auth/login" && res.status === 401)
      message = "Неверный логин или пароль";
    else if (path === "/auth/register" && res.status === 409)
      message = "Логин или почта уже заняты";
    else if (Array.isArray(detail))
      message += " · " + detail.map((d) => d.loc?.slice(-1)).join(", ");
    else if (typeof detail === "string" && [400, 409, 422].includes(res.status))
      message += " · " + detail;
    throw Object.assign(new Error(message), { status: res.status });
  }
  if (res.status === 204) return;
  return path.startsWith("/downloads/") ||
    res.headers.get("content-type")?.startsWith("image/")
    ? res.blob()
    : res.json();
}
export function go(hash) {
  if (location.hash === "#" + hash)
    window.dispatchEvent(new Event("hashchange"));
  else location.hash = hash;
}
export const reload = () => window.dispatchEvent(new Event("hashchange"));
export function requireUser() {
  if (!state.user) {
    actions.login();
    return false;
  }
  return true;
}
export async function all(path) {
  const rows = [];
  for (;;) {
    const batch = await api(
      path +
        (path.includes("?") ? "&" : "?") +
        "limit=100&offset=" +
        rows.length,
    );
    rows.push(...batch);
    if (batch.length < 100) return rows;
  }
}
