import {
  api,
  all,
  actions,
  pages,
  forms,
  esc,
  link,
  btn,
  empty,
  go,
  reload,
  notify,
  state,
  field,
  modal,
} from "./core.js";
export const status = {
  draft: "Черновик",
  pending_review: "На проверке",
  published: "Опубликован",
  rejected: "Отклонён",
  archived: "В архиве",
};
const roles = { developer: "Разработчик", publisher: "Издатель" };
const permissions = {
  edit_metadata: "Карточка",
  manage_images: "Изображения",
  edit_requirements: "Требования",
  upload_builds: "Загрузка файлов",
  manage_versions: "Версии",
  manage_prices: "Цены",
  manage_discounts: "Скидки",
  view_sales: "Продажи",
  submit_review: "Отправка на проверку",
};
const checks = (name, labels, values = []) =>
  `<div class="actions">${Object.entries(labels)
    .map(
      ([k, v]) =>
        `<label class="tick"><input type="checkbox" name="${name}" value="${k}" ${values.includes(k) ? "checked" : ""}>${esc(v)}</label>`,
    )
    .join("")}</div>`;
const titles = (codes) => codes.map((k) => roles[k]).join(", ") || "Без роли";
export const shell = (title, body) =>
  `<div class="wrap narrow"><h1>${esc(title)}</h1>${body}</div>`;
const pending = (rows) => rows.filter((r) => r.status === "pending");
pages.projects = async () => {
  const [items, inbox] = await Promise.all([
    all("/projects"),
    api("/invitations"),
  ]);
  return shell(
    "Мои проекты",
    `<div class="row"><small>Мой ID · ${state.user.id}</small>${btn("Новый проект", "create", "", "primary")}</div>
 ${pending(inbox)
   .map(
     (i) =>
       `<article>Приглашение в проект №${i.product_id} от пользователя №${i.invited_by}<p>${titles(i.roles)}</p>${btn("Принять", "accept", i.id)} ${btn("Отклонить", "decline", i.id)}</article>`,
   )
   .join("")}
 ${items.map((p) => link(`<strong>${esc(p.title)}</strong><small>${status[p.status]} →</small>`, "project/" + p.id, "project-row row")).join("") || empty("Создайте свой проект или примите приглашение")}`,
  );
};
actions.create = () =>
  modal(`<h2>Новый проект</h2><form data-form="project">${field("Название", "title", "", 'required maxlength="200"')}
 ${field("Код проекта", "slug", "", 'required pattern="[a-z0-9]+(-[a-z0-9]+)*" maxlength="150" placeholder="my-game"')}
 <label>Тип<select name="product_type"><option value="game">Игра</option><option value="software">Программа</option></select></label><button class="primary">Создать черновик</button></form>`);
forms.project = async (d) =>
  go("project/" + (await api("/projects", "POST", d)).id);
function team(id, members, outbox, owner) {
  return `<h2>Команда</h2>${members
    .map(
      (
        m,
      ) => `<article><div class="row"><strong>Пользователь №${m.user_id}</strong><span>${m.is_owner ? "Владелец" : titles(m.roles)}</span></div>
 ${
   owner && !m.is_owner
     ? `<details><summary>Настроить доступ</summary>${["roles", "permissions"].map((key) => `<form data-form="access" data-path="/projects/${id}/members/${m.user_id}/${key}">${checks(key, key === "roles" ? roles : permissions, m[key])}<button>${key === "roles" ? "Сохранить роли" : "Сохранить дополнительные права"}</button></form>`).join("")}
 ${btn("Исключить из проекта", "kick", id + "/" + m.user_id)}</details>`
     : ""
 }</article>`,
    )
    .join("")}
 ${
   owner
     ? `<article><h3>Пригласить участника</h3><form data-form="invite" data-id="${id}">${field("ID пользователя", "invited_user_id", "", "type=number min=1 required")}${checks("roles", roles)}<button>Пригласить</button></form>
 ${pending(outbox)
   .map(
     (i) =>
       `<div class="row">Ожидает ответа · №${i.invited_user_id} ${btn("Отозвать", "revoke", i.id)}</div>`,
   )
   .join("")}</article>`
     : ""
 }`;
}
forms.access = async (_, form, data) => {
  const path = form.dataset.path,
    key = path.split("/").pop();
  await api(path, "PATCH", { [key]: data.getAll(key) });
  notify("Доступ обновлён");
  reload();
};
forms.invite = async (d, f, data) => {
  await api("/projects/" + f.dataset.id + "/invitations", "POST", {
    invited_user_id: Number(d.invited_user_id),
    roles: data.getAll("roles"),
  });
  notify("Приглашение отправлено");
  reload();
};
for (const verb of ["accept", "decline", "revoke"])
  actions[verb] = async (id) => {
    const base = "/invitations/" + id;
    if (verb === "revoke") await api(base, "DELETE");
    else await api(base + "/" + verb, "POST");
    reload();
  };
actions.kick = async (key) => {
  const [id, user] = key.split("/");
  if (confirm("Исключить участника №" + user + "?")) {
    await api("/projects/" + id + "/members/" + user, "DELETE");
    reload();
  }
};
import { editor } from "./editor.js";
pages.project = async (id) => {
  const base = "/projects/" + id;
  const [p, members, { permissions }] = await Promise.all([
    api(base),
    api(base + "/members"),
    api(base + "/permissions/me"),
  ]);
  const owner = p.owner_user_id === state.user.id;
  const outbox = owner ? await api(base + "/invitations") : [];
  return shell(
    p.title,
    `<div class="row">${link("← Мои проекты", "projects")}<span>№${id} · ${status[p.status]}</span></div>
 ${p.moderation_reason ? "<p>" + esc(p.moderation_reason) + "</p>" : ""}
 <p>${esc(p.description)}</p>${await editor(p, permissions)}${team(id, members, outbox, owner)}`,
  );
};
