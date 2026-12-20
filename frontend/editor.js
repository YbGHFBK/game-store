import {
  $,
  esc,
  link,
  btn,
  actions,
  forms,
  pages,
  state,
  field,
  modal,
  notify,
  api,
  empty,
  go,
  options,
  reload,
  money,
  all,
} from "./core.js";
import { requirements } from "./shop.js";
const types = [
  ["game", "Игра"],
  ["software", "Программа"],
];
const groups = [
  ["developers", "Разработчик"],
  ["publishers", "Издатель"],
  ["categories", "Категория"],
];
function requirement(q = {}) {
  return `<fieldset class="fields">
 ${field("Платформа", "platform", q.platform ?? "Windows", "required maxlength=64")}
 <label>Уровень<select name="requirement_type">${options(
   [
     ["minimum", "Минимальные"],
     ["recommended", "Рекомендуемые"],
   ],
   q.requirement_type,
 )}</select></label>
 ${[
   ["os", "ОС"],
   ["processor", "Процессор"],
   ["graphics", "Видеокарта"],
   ["memory_mb", "ОЗУ, МБ"],
   ["storage_mb", "Место на диске, МБ"],
 ]
   .map(([key, title]) =>
     field(
       title,
       key,
       q[key],
       key.endsWith("_mb") ? "type=number min=1" : "maxlength=200",
     ),
   )
   .join("")}
 <label>Примечания<textarea name="additional_notes">${esc(q.additional_notes)}</textarea></label>
 <button type="button" data-action="dropReq">Убрать требования</button></fieldset>`;
}
actions.addReq = (_, b) => b.insertAdjacentHTML("beforebegin", requirement());
actions.dropReq = (_, b) => b.closest("fieldset").remove();
async function metadata(p) {
  const [dev, pub, cats] = await Promise.all(
    groups.map(([key]) => all("/" + key)),
  );
  const company = (key, label, rows) =>
    `<label>${label}<select name="${key}">${options([["", "Не выбран"], ...rows.map((r) => [r.id, r.name])], p[key])}</select></label>`;
  return `<div class="fields">${field("Название", "title", p.title, "required maxlength=200")}
 <label>Тип<select name="product_type">${options(types, p.product_type)}</select></label>
 ${company("developer_id", "Разработчик", dev)}${company("publisher_id", "Издатель", pub)}
 ${field("Дата выхода", "release_date", p.release_date, "type=date")}${field("Возраст", "age_rating", p.age_rating, "type=number min=0 max=18")}</div>
 <label>Описание<textarea name="description">${esc(p.description)}</textarea></label>
 <fieldset><legend>Категории</legend><div class="actions">${cats.map((c) => `<label class="tick"><input type="checkbox" name="category_ids" value="${c.id}" ${p.category_ids.includes(c.id) ? "checked" : ""}>${esc(c.name)}</label>`).join("") || "Попросите администратора создать категории"}</div></fieldset>`;
}
function editData(form) {
  const data = Object.fromEntries(new FormData(form));
  if ("title" in data) {
    data.category_ids = new FormData(form).getAll("category_ids").map(Number);
    for (const key of [
      "developer_id",
      "publisher_id",
      "release_date",
      "age_rating",
    ])
      data[key] = data[key] || null;
  }
  if (form.querySelector("[data-action=addReq]")) {
    data.requirements = Array.from(
      form.querySelectorAll("fieldset.fields"),
      (row) => {
        const req = {};
        for (const input of row.querySelectorAll("[name]")) {
          delete data[input.name];
          if (input.value.trim()) req[input.name] = input.value.trim();
        }
        return req;
      },
    );
  }
  return data;
}
forms.edit = async (_, form) => {
  await api("/projects/" + form.dataset.id, "PATCH", editData(form));
  notify("Карточка сохранена");
  reload();
};
function fileRow(f, admin = false) {
  return `<article><strong>${esc(f.platform)} · ${esc(f.version)}</strong>
 <p>${esc(f.file_name)} · ${f.file_size.toLocaleString("ru-RU")} байт</p>
 <small>SHA-256 · ${esc(f.checksum_sha256)}</small>
 <div class="actions">${f.is_active ? "Активна" : "Не активна"}
 ${admin || f.is_active ? btn(f.is_active ? "Отключить" : "Активировать", admin ? "activate" : "withdraw", f.product_id + "/" + f.id, f.is_active ? "" : "primary") : ""}</div></article>`;
}
function pictures(p, admin = false) {
  return p.images
    .map(
      (
        i,
      ) => `<div class="actions">${btn((i.image_type === "cover" ? "Обложка" : "Скриншот") + " №" + i.id, "preview", (admin ? "admin/products" : "projects") + "/" + p.id + "/images/" + i.id)}
 ${admin ? "" : btn("Удалить", "deleteImage", p.id + "/images/" + i.id)}</div>`,
    )
    .join("");
}
actions.preview = async (path) => {
  const src = URL.createObjectURL(await api("/" + path));
  modal(`<img src="${src}" alt="Предпросмотр">`);
  $("dialog").addEventListener("close", () => URL.revokeObjectURL(src), {
    once: true,
  });
};
actions.deleteImage = async (path) => {
  if (confirm("Удалить изображение?")) {
    await api("/projects/" + path, "DELETE");
    reload();
  }
};
export async function editor(p, permissions) {
  const can = (key) => permissions.includes(key);
  if (p.status === "archived") return "";
  const [meta, files] = await Promise.all([
    can("edit_metadata") ? metadata(p) : "",
    can("manage_versions") ? api("/projects/" + p.id + "/files") : [],
  ]);
  const fields =
    meta +
    (can("manage_prices")
      ? field(
          "Цена, BYN",
          "price",
          p.price,
          "type=number min=0 step=0.01 required",
        )
      : "") +
    (can("manage_discounts")
      ? field(
          "Скидка, %",
          "discount_percent",
          p.discount_percent,
          "type=number min=0 max=100 required",
        )
      : "") +
    (can("edit_requirements")
      ? `<h3>Системные требования</h3>${p.requirements.map(requirement).join("")}<button type="button" data-action="addReq">Добавить требования</button>`
      : "");
  return `${["pending_review", "published"].includes(p.status) ? "<p>Изменения карточки или изображений вернут проект в черновики.</p>" : ""}
 ${fields ? `<details><summary>Редактировать карточку</summary><form data-form="edit" data-id="${p.id}">${fields}<button class="primary">Сохранить карточку</button></form></details>` : ""}
 ${
   can("manage_images")
     ? `<details><summary>Изображения · ${p.images.length}</summary>${pictures(p)}
 <form data-form="upload" data-path="/projects/${p.id}/images"><label>Тип изображения<select name="image_type"><option value="cover">Обложка</option><option value="screenshot">Скриншот</option></select></label>
 ${field("Позиция", "sort_order", 0, "type=number min=0 required")}<label>PNG или JPEG до 5 МиБ<input type="file" name="file" accept="image/jpeg,image/png" required></label>
 <button>Загрузить изображение</button></form></details>`
     : ""
 }
 ${
   can("upload_builds") || can("manage_versions")
     ? `<details><summary>Версии и дистрибутивы</summary>${files.map((f) => fileRow(f)).join("")}
 ${
   can("upload_builds")
     ? `<form data-form="upload" data-path="/projects/${p.id}/files">
 ${field("Версия", "version", "1.0.0")}${field("Платформа", "platform", "windows")}
 <label>Дистрибутив ZIP<input name="file" type="file" accept=".zip" required></label>
 <button>Загрузить ZIP</button></form>`
     : ""
 }</details>`
     : ""
 }
 ${can("submit_review") && ["draft", "rejected"].includes(p.status) ? `<p>Для проверки укажите описание, разработчика, категорию и минимальные требования. Для публикации загрузите ZIP.</p>${btn("Отправить на проверку", "submitReview", p.id, "primary")}` : ""}`;
}
forms.upload = async (_, form, data) => {
  await api(form.dataset.path, "POST", data);
  document.addEventListener(
    "rendered",
    () => {
      const details = document
        .querySelector('form[data-path="' + form.dataset.path + '"]')
        ?.closest("details");
      if (details) {
        details.open = true;
        details.scrollIntoView({ block: "center" });
      }
    },
    { once: true },
  );
  notify("Файл загружен");
  reload();
};
actions.submitReview = async (id) => {
  await api("/projects/" + id + "/submit-review", "POST");
  notify("Отправлено на проверку");
  reload();
};
actions.withdraw = async (key) => {
  const [id, file] = key.split("/");
  if (
    confirm("Отключить версию? Без активных версий продукт уйдёт с витрины.")
  ) {
    await api("/projects/" + id + "/files/" + file, "PATCH", {
      is_active: false,
    });
    reload();
  }
};
pages.admin = async () => {
  const [products, files] = await Promise.all([
    all("/admin/moderation/products"),
    all("/admin/moderation/files"),
  ]);
  return `<div class="wrap narrow"><h1>Модерация</h1>
 <h2>Карточки · ${products.length}</h2>
 ${products.map((p) => link(esc(p.title) + " →", "moderate/" + p.id, "project-row row")).join("") || "Нет заявок"}
 <h2>Неактивные версии · ${files.length}</h2>
 ${files.map((f) => link("Проект №" + f.product_id + " · " + esc(f.file_name) + " →", "moderate/" + f.product_id, "project-row row")).join("") || "Нет файлов"}
 <h2>Справочники</h2>${groups.map(([key, title]) => `<details><summary>${title}</summary><form data-form="reference" data-key="${key}">${field("Название", "name")}${key === "categories" ? field("Код латиницей", "slug") : ""}<button>Добавить</button></form></details>`).join("")}</div>`;
};
forms.reference = async (data, f) => {
  await api("/admin/" + f.dataset.key, "POST", data);
  f.reset();
  notify("Добавлено в справочник");
};
pages.moderate = async (id) => {
  const base = "/admin/products/" + id;
  const [p, files] = await Promise.all([api(base), api(base + "/files")]);
  const refs = await Promise.all([
    p.developer_id && api("/developers/" + p.developer_id),
    p.publisher_id && api("/publishers/" + p.publisher_id),
    ...p.category_ids.map((i) => api("/categories/" + i)),
  ]);
  return `<div class="wrap narrow">${link("← Модерация", "admin", "text")}<h1>${esc(p.title)}</h1>
 <strong>${money(p.final_price)} · ID владельца ${p.owner_user_id}</strong><p>${refs
   .filter(Boolean)
   .map((r) => esc(r.name))
   .join(" · ")}</p>
 <p>${esc(p.description)}</p>${pictures(p, true)}${requirements(p)}
 <h2>Дистрибутивы</h2>${files.map((f) => fileRow(f, true)).join("") || "Нет загруженных версий"}
 ${
   p.status === "pending_review"
     ? `<h2>Решение</h2>${files.some((f) => f.is_active) ? btn("Опубликовать", "publish", id, "primary") : "Сначала активируйте версию"}
 <form data-form="reject" data-id="${id}">${field("Причина отклонения", "reason", "", "required maxlength=2000")}<button>Отклонить</button></form>`
     : "Карточка вне очереди проверки"
 }</div>`;
};
actions.activate = async (key, b) => {
  const active = b.textContent === "Активировать";
  if (!active && !confirm("Отключить эту версию?")) return;
  await api("/admin/files/" + key.split("/")[1], "PATCH", {
    is_active: active,
  });
  reload();
};
actions.publish = async (id) => {
  await api("/admin/products/" + id + "/publish", "POST");
  notify("Продукт опубликован");
  go("admin");
};
forms.reject = async (data, f) => {
  await api("/admin/products/" + f.dataset.id + "/reject", "POST", data);
  notify("Карточка отклонена");
  go("admin");
};
