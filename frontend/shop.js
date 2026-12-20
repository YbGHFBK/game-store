import {
  $,
  esc,
  link,
  icon,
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
  pager,
  money,
  all,
  requireUser,
} from "./core.js";
export function image(p, shot = -1) {
  const cover = p.images.find((i) => i.image_type === "cover") || p.images[0];
  const url = (
    p.images.filter((i) => i.image_type === "screenshot")[shot] || cover
  )?.url;
  return url
    ? `<img alt="" src="${esc(url)}" ${shot < 0 ? 'loading="lazy"' : ""}>`
    : '<div class="blank">Game Store</div>';
}
export function price(p) {
  return `<span class="price">${p.discount_percent ? `<small>−${p.discount_percent}%</small><s>${money(p.price)}</s>` : ""}${money(p.final_price)}</span>`;
}
export function cards(rows) {
  return `<div class="grid">${rows.map((p) => link(image(p) + "<strong>" + esc(p.title) + "</strong>" + price(p), "product/" + p.id, "card")).join("")}</div>`;
}
function shelf(title, rows, href = "") {
  return rows.length
    ? `<section><div class="row"><h2>${title}</h2>${href ? link("Все " + icon("arrow"), href, "more") : ""}</div>${cards(rows)}</section>`
    : "";
}
const featured = [
  ["Monster Hunter Wilds", 1],
  ["Outer Wilds", 0],
  ["Shadow of the Tomb Raider", 3],
  ["Satisfactory", 0],
];
let slides = [],
  selected = 0,
  wishes = new Set();
function buy(p) {
  return `<div class="actions">${btn("В корзину", "add", p.id, "primary")}<button class="heart" data-action="heart" data-id="${p.id}" aria-pressed="${wishes.has(p.id)}" aria-label="Избранное">${icon("heart", wishes.has(p.id))}</button></div>`;
}
actions.heart = async (id, b) => {
  if (!requireUser()) return;
  const i = +id,
    remove = wishes.has(i);
  if (remove) {
    await api("/wishlist/items/" + i, "DELETE");
    wishes.delete(i);
  } else {
    await api("/wishlist/items", "POST", { product_id: i });
    wishes.add(i);
  }
  b.innerHTML = icon("heart", !remove);
  b.setAttribute("aria-pressed", String(!remove));
  notify(remove ? "Удалено из избранного" : "Добавлено в избранное");
};
async function wishlist() {
  wishes = new Set(
    state.user ? (await all("/wishlist")).map((x) => x.product_id) : [],
  );
}
function hero() {
  const [p, shot] = slides[selected];
  return `${image(p, shot)}<div class="feature"><small>В центре внимания</small>
 <h1 class="${p.title.length > 24 ? "long" : ""}">${link(esc(p.title), "product/" + p.id)}</h1>${price(p)}${buy(p)}</div>
 <div class="dots">${slides.map(([item], i) => `<button data-action="slide" data-id="${i}" aria-label="${esc(item.title)}" aria-current="${i === selected}"></button>`).join("")}</div>`;
}
actions.slide = (id) => {
  selected = Number(id);
  $(".hero").innerHTML = hero();
};
const recs = async () =>
  state.user ? api("/recommendations/me?limit=4") : null;
pages.home = async () => {
  const [top, newest, personal, , ...picks] = await Promise.all([
    api("/products?sort=rating&limit=16"),
    api("/products?sort=newest&limit=4"),
    recs(),
    wishlist(),
    ...featured.map(([title]) =>
      api("/products?limit=1&search=" + encodeURIComponent(title)),
    ),
  ]);
  if (!top.length)
    return empty(
      "В каталоге пока нет опубликованных продуктов",
      link("Создать проект", "projects", "button"),
    );
  const choices = picks.flatMap((rows, i) =>
    rows.length ? [[rows[0], featured[i][1]]] : [],
  );
  const other = top.filter((p) => !choices.some(([q]) => q.id === p.id));
  while (choices.length < 4 && other.length) choices.push([other.shift(), 0]);
  slides = choices;
  selected = 0;
  const deals = top.filter((p) => p.discount_percent).slice(0, 4);
  const seen = new Set();
  function uniqueShelf(title, rows, href) {
    const key = rows.map((p) => p.id).sort().join(",");
    if (seen.has(key)) return "";
    seen.add(key);
    return shelf(title, rows, href);
  }
  const group = (data, title, href) =>
    data
      ? uniqueShelf(
          data.strategy === "personalized"
            ? title
            : "По рейтингу · " + (href === "game" ? "игры" : "программы"),
          data.items.map((i) => i.product),
          "catalog?product_type=" + href,
        )
      : "";
  return `<div class="hero">${hero()}</div><div class="wrap home">${uniqueShelf("Популярное", other.slice(0, 4), "catalog?sort=rating")}${group(personal?.games, "Игры для вас", "game")}${uniqueShelf("Со скидкой", deals)}${uniqueShelf("Новинки", newest, "catalog?sort=newest")}${group(personal?.software, "Программы для вас", "software")}</div>`;
};
forms.catalog = ({ search, mode, ...data }) => {
  if (mode === "semantic" && !search.trim())
    return notify("Опишите, что хотите найти");
  const q = new URLSearchParams(mode === "semantic" ? { mode } : { ...data });
  if (search.trim()) q.set("search", search.trim());
  for (const k of [...q.keys()]) if (!q.get(k)) q.delete(k);
  go("catalog?" + q);
};
pages.catalog = async (_, q) => {
  const page = Math.max(1, parseInt(q.get("page")) || 1);
  const semantic = q.get("mode") === "semantic" && q.get("search");
  const params = new URLSearchParams();
  for (const k of [
    "search",
    "sort",
    "product_type",
    "category",
    "min_price",
    "max_price",
  ])
    if (q.get(k)) params.set(k, q.get(k));
  const url = semantic
    ? "/products/search/semantic?limit=24&q=" + encodeURIComponent(semantic)
    : "/products?limit=16&page=" + page + "&" + params;
  const [rows, categories] = await Promise.all([api(url), all("/categories")]);
  const select = (key, title, pairs) =>
    `<select name="${key}" aria-label="${title}">${options(pairs, q.get(key))}</select>`;
  return `<div class="wrap"><h1>Каталог</h1><form data-form="catalog">
 <div class="actions">${select("mode", "Тип поиска", [
   ["title", "По названию"],
   ["semantic", "По смыслу"],
 ])}
 <input aria-label="Запрос" name="search" value="${esc(q.get("search"))}" placeholder="Название или описание игры" maxlength="200"><button class="primary">Найти</button>${link("Сбросить", "catalog", "text")}</div>
 <div class="actions filters">${select("product_type", "Тип", [
   ["", "Все продукты"],
   ["game", "Игры"],
   ["software", "Программы"],
 ])}
 ${select("category", "Категория", [["", "Все категории"], ...categories.map((c) => [c.slug, c.name])])}
 ${select("sort", "Сортировка", [
   ["id", "По умолчанию"],
   ["rating", "По рейтингу"],
   ["title", "По названию"],
   ["newest", "Сначала новые"],
   ["price_asc", "Сначала дешевле"],
   ["price_desc", "Сначала дороже"],
 ])}
 ${["min_price", "max_price"].map((k, i) => `<input type="number" step=".01" min="0" name="${k}" value="${esc(q.get(k))}" placeholder="${i ? "До" : "От"} BYN" aria-label="${i ? "До" : "От"} белорусских рублей">`).join("")}</div>
 <small class="semantic">Поиск по смыслу показывает до 24 совпадений без дополнительных фильтров</small></form>
 ${rows.length ? cards(semantic ? rows.map((r) => r.product) : rows) : empty("Ничего не найдено")}
 ${semantic ? "" : pager("catalog?" + params + "&page=", page, rows.length === 16)}</div>`;
};
export function requirements(p) {
  return p.requirements
    .map(
      (q) =>
        `<details><summary>${esc(q.platform)} · ${q.requirement_type === "minimum" ? "Минимальные" : "Рекомендуемые"}</summary><p>${[q.os, q.processor, q.graphics, q.memory_mb && q.memory_mb + " МБ ОЗУ", q.storage_mb && q.storage_mb + " МБ на диске", q.additional_notes].filter(Boolean).map(esc).join("<br>")}</p></details>`,
    )
    .join("");
}
actions.zoom = (_, b) => modal(b.querySelector("img").outerHTML);
pages.product = async (id) => {
  const [p, similar, reviews] = await Promise.all([
    api("/products/" + id),
    api("/products/" + id + "/similar?limit=4"),
    api("/products/" + id + "/reviews"),
    wishlist(),
  ]);
  const company = p.developer_id
    ? await api("/developers/" + p.developer_id)
    : null;
  return `<div class="wrap">${link("← Каталог", "catalog", "text")}
 <div class="split"><div><div class="cover">${image(p)}</div>
 <div class="grid shots">${p.images
   .filter((i) => i.image_type === "screenshot")
   .map((i) =>
     btn('<img alt="Открыть скриншот" src="' + esc(i.url) + '">', "zoom"),
   )
   .join("")}</div></div>
 <section><small>${esc(company?.name)} ${esc(p.release_date)} · ${p.product_type === "game" ? "Игра" : "Программа"}</small><h1>${esc(p.title)}</h1><p>${esc(p.description)}</p>${price(p)}${buy(p)}</section></div>
 <h2>Системные требования</h2>${requirements(p) || "Не указаны"}
 ${shelf(
   "Похожие продукты",
   similar.map((r) => r.product),
 )}
 <h2>Отзывы · ${p.review_count} ${p.average_rating ? "★ " + p.average_rating : ""}</h2>
 ${reviews.map((r) => `<article>★ ${r.rating}<p>${esc(r.content)}</p></article>`).join("") || "Пока нет отзывов"}</div>`;
};
