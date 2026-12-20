# REST API Game Store

Для локального запуска базовый адрес — `http://127.0.0.1:8000`, для [демонстрации](demo.md) — `http://127.0.0.1:18000`. К прикладным маршрутам ниже добавляйте `/api/v1`. Спецификация доступна по `/openapi.json`, интерактивные формы — по `/docs`. Версия приложения 1.0.0 и префикс API v1 меняются независимо.

## Доступ и форматы

- Отправьте `POST /auth/login` с JSON-полями `username` и `password`. Для защищённых запросов передавайте `Authorization: Bearer <access_token>`. В Swagger UI вставляйте в Authorize только значение токена.
- Браузер получает HttpOnly cookie `refresh_token` для `/api/v1/auth`. Для обновления и выхода нужен заголовок `X-CSRF-Protection: 1`. При обновлении сервер заменяет refresh-токен. При наличии Origin он должен совпадать с адресом сервера.
- Административные маршруты требуют роли admin. Для проектов сервер проверяет полномочия по конкретному продукту, для заказов — покупателя, для скачивания — лицензию и активность файла.
- По умолчанию тела запросов и ответов используют JSON. Изображения и сборки загружаются через multipart/form-data. Для списков с параметрами `offset` и `limit` первое смещение равно нулю.
- Только опубликованные продукты видны в публичном каталоге. В избранное можно добавить продукт без покупки. Для отзыва нужна лицензия. У пользователя может быть один отзыв на продукт с оценкой от 1 до 5.

## Пример покупки

Подставьте ID опубликованного продукта вместо 42. Все три запроса требуют Bearer и `Content-Type: application/json`.

```http
POST /api/v1/cart/items

{"product_id":42}
```

```http
POST /api/v1/orders

{"idempotency_key":"checkout-001"}
```

Заказ содержит снимки цен и сумму в белорусских рублях (BYN). Сервер вычисляет её по корзине. Для оплаты замените 17 значением `id` из ответа.

```http
POST /api/v1/orders/17/payments

{"idempotency_key":"charge-001","payment_method":"mock"}
```

При успехе платёж получает статус `succeeded`, заказ — `paid`. Проверить результат можно через `GET /orders/17` и `GET /library`.

| Ситуация | Поведение сервера |
| --- | --- |
| Повтор оформления с прежним ключом | Возвращает исходный заказ этого покупателя даже после изменения корзины. Для следующего заказа нужен новый ключ. |
| Повтор оплаты с тем же ключом и методом | Возвращает сохранённую попытку, включая отказ. Смена метода под тем же ключом вызывает 409. |
| Метод `mock_decline` в новом ожидающем заказе | Платёж получает `failed`. Заказ остаётся `pending`. Для новой попытки нужен новый ключ. |
| Новый ключ после успешной оплаты | Сервер возвращает успешный платёж. Лицензии повторно не выдаются. |
| Отмена | Только из `pending`. После отмены новая попытка оплаты невозможна. |

## Валюта

Цены каталога, фильтры, корзина и новые заказы используют BYN. У старых заказов сохраняются снимки цен в RUB. Валюту платежа определяет поле `currency` соответствующего заказа. Скидка применяется к базовой цене с округлением до копейки.

В отчётах администратора и проекта параметр `currency` по умолчанию равен `BYN`. Для истории запросите `?currency=RUB`. Суммы в разных валютах не складываются.

## Ошибки

Ответ содержит поле `detail`. Например, заказ с пустой корзиной и новым ключом возвращает HTTP 409 и `{"detail":"Empty cart"}`. При ошибке валидации 422 поле содержит список с типом ошибки, расположением поля и сообщением. Значение пароля в ответ не включается.

| Код | Что проверить |
| --- | --- |
| 401 | Срок действия токена, активность учётной записи или данные входа |
| 403 | Права на действие, лицензию или защитный заголовок |
| 404 | Наличие и доступность ресурса |
| 409 | Текущее состояние заказа, продукта или приглашения |
| 413 | Размер загружаемых данных |
| 422 | Обязательные поля, типы и диапазоны значений |
| 429 | Частоту запросов входа |
| 503 | Доступность БД при обращении к `/ready` |

## Справочник операций

В таблицах приведены методы, параметры строки запроса, схемы тела и успешного ответа. Звёздочка означает обязательный параметр запроса. Для точных типов полей откройте Schemas в Swagger UI.

### Публичный доступ

| Метод и путь | Параметры | Тело | Ответ |
| --- | --- | --- | --- |
| `POST /auth/login` | — | LoginRequest | 200 AccessTokenResponse |
| `POST /auth/register` | — | UserCreate | 201 UserRead |
| `GET /categories/{item_id}` | — | — | 200 CategoryRead |
| `GET /categories` | search, offset, limit | — | 200 CategoryRead[] |
| `GET /developers/{item_id}` | — | — | 200 CompanyRead |
| `GET /developers` | search, offset, limit | — | 200 CompanyRead[] |
| `GET /products/search/semantic` | q*, limit | — | 200 RankedProductRead[] |
| `GET /products/{product_id}/images/{image_id}` | — | — | 200 JPEG / PNG |
| `GET /products/{product_id}/reviews` | offset, limit | — | 200 ReviewRead[] |
| `GET /products/{product_id}/similar` | limit | — | 200 RankedProductRead[] |
| `GET /products/{product_id}` | — | — | 200 PublicProductRead |
| `GET /products` | page, limit, sort, search, product_type, category, min_price, max_price | — | 200 PublicProductRead[] |
| `GET /publishers/{item_id}` | — | — | 200 CompanyRead |
| `GET /publishers` | search, offset, limit | — | 200 CompanyRead[] |

### Сессия с cookie

| Метод и путь | Параметры | Тело | Ответ |
| --- | --- | --- | --- |
| `POST /auth/logout` | — | — | 204 — |
| `POST /auth/refresh` | — | — | 200 AccessTokenResponse |

### Авторизованный пользователь

| Метод и путь | Параметры | Тело | Ответ |
| --- | --- | --- | --- |
| `DELETE /cart/items/{product_id}` | — | — | 204 — |
| `POST /cart/items` | — | CartAdd | 201 CartRead |
| `GET /cart` | — | — | 200 CartRead |
| `DELETE /cart` | — | — | 204 — |
| `GET /downloads/{file_id}` | — | — | 200 application/zip |
| `GET /library/{product_id}/files` | platform | — | 200 BuildRead[] |
| `GET /library/{product_id}` | — | — | 200 Ownership |
| `GET /library` | offset, limit | — | 200 LibraryEntry[] |
| `POST /orders/{order_id}/cancel` | — | — | 200 OrderRead |
| `POST /orders/{order_id}/payments` | — | PaymentRequest | 200 PaymentRead |
| `GET /orders/{order_id}/payments` | offset, limit | — | 200 PaymentRead[] |
| `GET /orders/{order_id}` | — | — | 200 OrderRead |
| `POST /orders` | — | Checkout | 200 OrderRead |
| `GET /orders` | offset, limit | — | 200 OrderRead[] |
| `POST /products/{product_id}/reviews` | — | ReviewCreate | 201 ReviewRead |
| `GET /recommendations/me` | limit | — | 200 RecommendationsRead |
| `PATCH /reviews/{review_id}` | — | ReviewEdit | 200 ReviewRead |
| `DELETE /reviews/{review_id}` | — | — | 204 — |
| `POST /users/me/password` | — | PasswordChange | 204 — |
| `GET /users/me` | — | — | 200 UserRead |
| `PATCH /users/me` | — | UserUpdate | 200 UserRead |
| `DELETE /wishlist/items/{product_id}` | — | — | 204 — |
| `POST /wishlist/items` | — | WishlistAdd | 201 WishlistEntry |
| `GET /wishlist` | offset, limit | — | 200 WishlistEntry[] |

### Администратор

| Метод и путь | Параметры | Тело | Ответ |
| --- | --- | --- | --- |
| `GET /admin/categories/{item_id}` | — | — | 200 CategoryRead |
| `PUT /admin/categories/{item_id}` | — | CategoryWrite | 200 CategoryRead |
| `DELETE /admin/categories/{item_id}` | — | — | 204 — |
| `GET /admin/categories` | search, offset, limit | — | 200 CategoryRead[] |
| `POST /admin/categories` | — | CategoryWrite | 201 CategoryRead |
| `GET /admin/developers/{item_id}` | — | — | 200 CompanyRead |
| `PUT /admin/developers/{item_id}` | — | CompanyWrite | 200 CompanyRead |
| `DELETE /admin/developers/{item_id}` | — | — | 204 — |
| `GET /admin/developers` | search, offset, limit | — | 200 CompanyRead[] |
| `POST /admin/developers` | — | CompanyWrite | 201 CompanyRead |
| `PATCH /admin/files/{file_id}` | — | Activation | 200 BuildRead |
| `DELETE /admin/images/{image_id}` | — | — | 204 — |
| `GET /admin/moderation/files` | offset, limit | — | 200 BuildRead[] |
| `GET /admin/moderation/products` | offset, limit | — | 200 ProjectRead[] |
| `GET /admin/orders` | status, offset, limit | — | 200 AdminOrderRead[] |
| `POST /admin/products/{product_id}/archive` | — | — | 200 ProjectRead |
| `POST /admin/products/{product_id}/files` | — | multipart/form-data | 201 BuildRead |
| `GET /admin/products/{product_id}/files` | — | — | 200 BuildRead[] |
| `GET /admin/products/{product_id}/images/{image_id}` | — | — | 200 JPEG / PNG |
| `POST /admin/products/{product_id}/images` | — | multipart/form-data | 201 ImageRead |
| `POST /admin/products/{product_id}/publish` | — | — | 200 ProjectRead |
| `POST /admin/products/{product_id}/reject` | — | Rejection | 200 ProjectRead |
| `GET /admin/products/{product_id}` | — | — | 200 ProjectRead |
| `PATCH /admin/products/{product_id}` | — | ProductUpdate | 200 ProjectRead |
| `GET /admin/products` | status, offset, limit | — | 200 ProjectRead[] |
| `POST /admin/products` | — | ProductCreate | 201 ProjectRead |
| `GET /admin/publishers/{item_id}` | — | — | 200 CompanyRead |
| `PUT /admin/publishers/{item_id}` | — | CompanyWrite | 200 CompanyRead |
| `DELETE /admin/publishers/{item_id}` | — | — | 204 — |
| `GET /admin/publishers` | search, offset, limit | — | 200 CompanyRead[] |
| `POST /admin/publishers` | — | CompanyWrite | 201 CompanyRead |
| `PATCH /admin/reviews/{review_id}` | — | Visibility | 200 ReviewRead |
| `GET /admin/reviews` | is_visible, offset, limit | — | 200 ReviewRead[] |
| `GET /admin/statistics/sales` | currency, start, end | — | 200 DailySales[] |
| `GET /admin/statistics/summary` | currency, start, end | — | 200 Totals |
| `GET /admin/statistics/top-products` | currency, start, end, limit | — | 200 ProductSales[] |
| `GET /admin/users/{user_id}` | — | — | 200 UserRead |
| `PATCH /admin/users/{user_id}` | — | AccountState | 200 UserRead |
| `GET /admin/users` | offset, limit | — | 200 UserRead[] |

### Проекты и приглашения

| Метод и путь | Параметры | Тело | Ответ |
| --- | --- | --- | --- |
| `POST /invitations/{invitation_id}/accept` | — | — | 200 InvitationRead |
| `POST /invitations/{invitation_id}/decline` | — | — | 200 InvitationRead |
| `DELETE /invitations/{invitation_id}` | — | — | 204 — |
| `GET /invitations` | — | — | 200 InvitationRead[] |
| `POST /projects/{product_id}/archive` | — | — | 200 ProjectRead |
| `GET /projects/{product_id}/audit-logs` | page, limit | — | 200 AuditRead[] |
| `PATCH /projects/{product_id}/files/{file_id}` | — | Activation | 200 BuildRead |
| `POST /projects/{product_id}/files` | — | multipart/form-data | 201 BuildRead |
| `GET /projects/{product_id}/files` | — | — | 200 BuildRead[] |
| `DELETE /projects/{product_id}/images/{image_id}` | — | — | 204 — |
| `GET /projects/{product_id}/images/{image_id}` | — | — | 200 JPEG / PNG |
| `POST /projects/{product_id}/images` | — | multipart/form-data | 201 ImageRead |
| `POST /projects/{product_id}/invitations` | — | InvitationCreate | 201 InvitationRead |
| `GET /projects/{product_id}/invitations` | — | — | 200 InvitationRead[] |
| `POST /projects/{product_id}/leave` | — | — | 204 — |
| `PATCH /projects/{product_id}/members/{user_id}/permissions` | — | PermissionUpdate | 200 MemberRead |
| `PATCH /projects/{product_id}/members/{user_id}/roles` | — | RoleUpdate | 200 MemberRead |
| `DELETE /projects/{product_id}/members/{user_id}` | — | — | 204 — |
| `GET /projects/{product_id}/members` | — | — | 200 MemberRead[] |
| `GET /projects/{product_id}/permissions/me` | — | — | 200 JSON |
| `GET /projects/{product_id}/statistics` | currency, start, end | — | 200 Totals |
| `POST /projects/{product_id}/submit-review` | — | — | 200 ProjectRead |
| `POST /projects/{product_id}/transfer-ownership` | — | OwnershipTransfer | 204 — |
| `GET /projects/{product_id}` | — | — | 200 ProjectRead |
| `PATCH /projects/{product_id}` | — | ProductUpdate | 200 ProjectRead |
| `POST /projects` | — | ProductCreate | 201 ProjectRead |
| `GET /projects` | offset, limit | — | 200 ProjectRead[] |

### Служебные маршруты без префикса

| Метод и путь | Параметры | Тело | Ответ |
| --- | --- | --- | --- |
| `GET /health` | — | — | 200 JSON |
| `GET /ready` | — | — | 200 JSON |
