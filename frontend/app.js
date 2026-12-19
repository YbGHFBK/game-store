import {
  $,
  esc,
  link,
  icon,
  btn,
  actions,
  api,
  forms,
  pages,
  state,
  field,
  modal,
  login,
  logout,
  restore,
  notify,
  empty,
  reload,
  go,
} from "./core.js";
import "./shop.js";
import "./projects.js";
import "./commerce.js";

function header(name, q) {
  const user = state.user;
  const nav = (title, key) => link(title, key, name === key ? "current" : "");
  $("header").innerHTML =
    `<a href="#home" class="brand"><svg viewBox="0 0 56 48" aria-hidden="true" fill="currentColor"><path d="M1 27h18L42 1l-9 20H16zm15 20 9-21h17l13-6H35z"/></svg>Game Store</a>
 <nav>${nav("Главная", "home")}${nav("Каталог", "catalog")}${nav("Библиотека", "library")}</nav>
 <form data-form="quick" class="search"><button aria-label="Искать">${icon("search")}</button><input name="search" aria-label="Поиск" placeholder="Поиск по магазину" maxlength="200" value="${esc(q.get("search"))}"></form>
 <div class="tools"><a href="#wishlist" aria-label="Избранное">${icon("heart")}</a><a href="#cart" aria-label="Корзина">${icon("bag")}</a>
 <details><summary aria-label="Меню профиля">${user ? esc(user.username[0].toUpperCase()) : icon("person")}</summary>
 <aside>${user ? `<strong>${esc(user.username)} · ID ${user.id}</strong>${link("Мои заказы", "orders")}${link("Мои проекты", "projects")}${user.role === "admin" ? link("Модерация", "admin") : ""}${btn("Выйти", "logout")}` : btn("Войти", "login") + btn("Регистрация", "register")}</aside></details></div>`;
}
function auth(reg = false) {
  modal(`<h2>${reg ? "Регистрация" : "Вход"}</h2><form data-form="${reg ? "register" : "login"}">
 ${field("Логин", "username", "", 'required maxlength="64" autocomplete="username"')}
 ${reg ? field("Электронная почта", "email", "", "type=email required autocomplete=email") : ""}
 ${field("Пароль", "password", "", `type="password" required minlength="8" maxlength="128" autocomplete="${reg ? "new" : "current"}-password"`)}
 ${reg ? "<small>От 8 до 128 символов</small>" : ""}
 <button class="primary">${reg ? "Создать аккаунт" : "Войти"}</button></form>
 ${reg ? btn("Уже есть аккаунт", "login", "", "text") : btn("Создать аккаунт", "register", "", "text")}`);
}
actions.login = () => auth();
actions.register = () => auth(true);
actions.logout = async () => {
  await logout();
  go("home");
};
actions.close = () => $("dialog").close();
actions.retry = reload;
forms.quick = ({ search }) =>
  go("catalog?" + new URLSearchParams({ search: search.trim() }));
forms.login = async ({ username, password }) => {
  await login(username, password);
  $("dialog").close();
  reload();
};
forms.register = async (data) => {
  await api("/auth/register", "POST", data);
  auth();
  $("#modal input").value = data.username;
  notify("Аккаунт создан. Войдите в магазин");
};
function failure(err) {
  const message =
    err instanceof TypeError
      ? "Не удалось выполнить запрос. Проверьте соединение"
      : err.message;
  if (err.status === 401 && !state.user && !$("dialog").open) reload();
  if ($("dialog").open) $("#modal .error").textContent = message;
  else notify(message);
}
async function run(fn, el) {
  if (el?.disabled) return;
  if (el) el.disabled = true;
  try {
    await fn();
  } catch (err) {
    failure(err);
  } finally {
    if (el) el.disabled = false;
  }
}
document.addEventListener("click", (e) => {
  const menu = $("header details");
  if (menu && !e.target.closest("summary")) menu.open = false;
  const b = e.target.closest("[data-action]");
  if (b) run(() => actions[b.dataset.action](b.dataset.id, b), b);
});
$("dialog").addEventListener("close", () => {
  if (!$("dialog").open) $("#modal").replaceChildren();
});
document.addEventListener("submit", (e) => {
  e.preventDefault();
  const form = e.target,
    data = new FormData(form);
  run(
    () => forms[form.dataset.form](Object.fromEntries(data), form, data),
    e.submitter,
  );
});
let version = 0;
async function render() {
  const id = ++version;
  const [path, query] = location.hash.slice(1).split("?");
  const [name = "home", param] = (path || "home").split("/");
  const q = new URLSearchParams(query);
  const main = $("main");
  $("dialog").close();
  header(name, q);
  window.scrollTo(0, 0);
  document.title = "Game Store";
  if (
    !state.user &&
    [
      "library",
      "cart",
      "wishlist",
      "projects",
      "project",
      "orders",
      "admin",
      "moderate",
    ].includes(name)
  ) {
    main.innerHTML = empty(
      "Войдите, чтобы открыть этот раздел",
      btn("Войти", "login", "", "primary"),
    );
    return;
  }
  main.innerHTML =
    '<div class="loader" role="status" aria-label="Загрузка"></div>';
  try {
    if (
      !Object.hasOwn(pages, name) ||
      (param !== undefined && !/^[1-9]\d*$/.test(param))
    )
      throw new Error("Страница не найдена");
    const content = await pages[name](Number(param), q);
    if (id !== version) return;
    main.innerHTML = content;
    document.dispatchEvent(new Event("rendered"));
    document.title = ($("h1")?.innerText || "Главная") + " — Game Store";
  } catch (err) {
    if (id !== version) return;
    if (err.status === 401) header(name, q);
    main.innerHTML = empty(
      err.message,
      err.status === 401
        ? btn("Войти", "login")
        : btn("Повторить", "retry") + link("На главную", "home", "button"),
    );
  }
}
try {
  await restore();
} catch (e) {
  notify(e.message);
}
window.addEventListener("hashchange", render);
render();
