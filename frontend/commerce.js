import {
  api,
  all,
  actions,
  pages,
  esc,
  link,
  btn,
  empty,
  go,
  reload,
  notify,
  state,
  money,
  requireUser,
  modal,
} from "./core.js";
const browse = link("Перейти в каталог", "catalog", "button");
const panel = (title, body) =>
  `<div class="wrap narrow"><h1>${title}</h1>${body}</div>`;
const orderNames = {
  pending: "Ожидает оплаты",
  paid: "Оплачен",
  cancelled: "Отменён",
};
actions.add = async (id) => {
  if (!requireUser()) return;
  await api("/cart/items", "POST", { product_id: +id });
  go("cart");
};
actions.removeCart = async (id) => {
  await api("/cart/items/" + id, "DELETE");
  reload();
};
actions.removeWish = async (id) => {
  await api("/wishlist/items/" + id, "DELETE");
  reload();
};
function line(item, wish = false) {
  const id = item.product_id;
  return `<article class="row"><strong>${item.available ? link(esc(item.title), "product/" + id) : "Недоступно · #" + id}</strong><div class="actions">${item.available ? money(item.final_price) : ""} ${wish && item.available ? btn("В корзину", "add", id, "primary") : ""} ${btn("Убрать", wish ? "removeWish" : "removeCart", id)}</div></article>`;
}
pages.wishlist = async () => {
  const rows = await all("/wishlist");
  return panel(
    "Избранное",
    rows.map((r) => line(r, true)).join("") ||
      empty("В избранном пока ничего нет", browse),
  );
};
pages.cart = async () => {
  const cart = await api("/cart");
  return panel(
    "Корзина",
    cart.items.length
      ? cart.items.map((i) => line(i)).join("") +
          `<div class="row"><h2>Итого · ${money(cart.total_amount, cart.currency)}</h2>${cart.items.every((i) => i.available) ? btn("Оформить заказ", "checkout", "", "primary") : "Уберите недоступные продукты"}</div>${browse} ${link("Мои заказы", "orders", "button")}`
      : empty("Корзина пуста", browse),
  );
};
async function submitOnce(url, data = {}) {
  const key = "gs:" + state.user.id + ":" + url;
  const id = sessionStorage.getItem(key) || crypto.randomUUID();
  sessionStorage.setItem(key, id);
  try {
    const result = await api(url, "POST", { ...data, idempotency_key: id });
    sessionStorage.removeItem(key);
    return result;
  } catch (err) {
    if (err.status < 500) sessionStorage.removeItem(key);
    throw err;
  }
}
actions.checkout = async () => {
  const order = await submitOnce("/orders");
  go("orders/" + order.id);
};
function orderCard(order) {
  return `<article><div class="row"><strong>Заказ №${order.id} · ${orderNames[order.status]}</strong><small>${new Date(order.created_at).toLocaleString("ru-RU")}</small></div>
 ${order.items.map((r) => `<p class="row">${esc(r.product_title)}<span>${money(r.final_price, order.currency)}</span></p>`).join("")}
 <strong>Итого · ${money(order.total_amount, order.currency)}</strong>
 ${order.status === "pending" ? `<p>Демонстрационная оплата без списания денег</p><div class="actions">${btn("Оплатить", "pay", order.id, "primary")}${btn("Отменить заказ", "cancel", order.id)}</div>` : ""}</article>`;
}
pages.orders = async (id) => {
  const rows = id ? [await api("/orders/" + id)] : await all("/orders");
  return panel(
    "Мои заказы",
    rows.map(orderCard).join("") +
      (id
        ? link("Все заказы", "orders", "button")
        : rows.length
          ? ""
          : empty("У вас пока нет заказов", browse)),
  );
};
actions.cancel = async (id) => {
  await api("/orders/" + id + "/cancel", "POST");
  reload();
};
actions.pay = async (id) => {
  const payment = await submitOnce("/orders/" + id + "/payments", {
    payment_method: "mock",
  });
  if (payment.status !== "succeeded") return notify("Оплата отклонена");
  notify("Заказ оплачен");
  go("library");
};
pages.library = async () => {
  const rows = await all("/library");
  return panel(
    "Библиотека",
    link("Мои заказы", "orders", "button") +
      (rows.length
        ? rows
            .map(
              (r) =>
                `<article class="row"><strong>${esc(r.title)}</strong>${btn("Скачать", "files", r.product_id, "primary")}</article>`,
            )
            .join("")
        : empty("Купленные игры и программы появятся здесь", browse)),
  );
};
actions.files = async (id) => {
  const rows = await api("/library/" + id + "/files");
  modal(
    "<h2>Версии</h2>" +
      (rows
        .map(
          (f) =>
            `<article><strong>${esc(f.platform)} · ${esc(f.version)}</strong><p>${esc(f.file_name)} · ${f.file_size.toLocaleString("ru-RU")} байт</p><button class="primary" data-action="download" data-id="${f.id}" data-file="${esc(f.file_name)}">Скачать ZIP</button></article>`,
        )
        .join("") || "Нет доступных файлов"),
  );
};
actions.download = async (id, b) => {
  const file = await api("/downloads/" + id);
  const a = document.createElement("a");
  a.href = URL.createObjectURL(file);
  a.download = b.dataset.file;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 60000);
};
