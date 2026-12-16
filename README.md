# Game Store

Информационная система цифровой дистрибуции компьютерных игр и программного обеспечения на основе модульного монолита.

![Status](https://img.shields.io/badge/status-in%20development-orange)
![Python](https://img.shields.io/badge/Python-3.12+-3776AB)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-database-4169E1)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)

## Содержание

- [О проекте](#о-проекте)
- [Функциональные возможности](#функциональные-возможности)
- [Математика и искусственный интеллект](#математика-и-искусственный-интеллект)
- [Технологический стек](#технологический-стек)
- [Архитектура](#архитектура)
- [Структура проекта](#структура-проекта)
- [База данных](#база-данных)
- [Взаимодействие модулей](#взаимодействие-модулей)
- [REST API](#rest-api)
- [Запуск проекта](#запуск-проекта)
- [Тестирование](#тестирование)
- [Безопасность](#безопасность)
- [Организация разработки](#организация-разработки)
- [Дорожная карта](#дорожная-карта)
- [Ограничения проекта](#ограничения-проекта)

## О проекте

Game Store — учебный проект платформы цифровой дистрибуции компьютерных игр и программного обеспечения, разрабатываемый в рамках курсовой работы на тему «Разработка серверной части информационной системы дистрибуции компьютерных игр и программного обеспечения».

Цель проекта — разработать серверную систему, обеспечивающую управление каталогом цифровых продуктов, регистрацию и авторизацию пользователей, оформление заказов, предоставление прав на приобретённые продукты и защищённое скачивание дистрибутивов.

## Функциональные возможности

Управление командой проекта основано на разрешениях конкретного продукта, по мотивам Steamworks, без отдельных профессиональных аккаунтов.

### Гость

- Просмотр каталога игр и программного обеспечения.
- Поиск, фильтрация, сортировка и пагинация.
- Поиск по смыслу запроса, подбор похожих продуктов и сортировка по рейтингу с учётом числа отзывов.
- Просмотр карточек продуктов, системных требований и отзывов.
- Регистрация и вход в систему.

### Авторизованный пользователь

- Управление профилем и паролем.
- Персональные рекомендации по библиотеке, списку желаемого и оценкам.
- Управление корзиной и списком желаемого.
- Оформление заказов и имитация оплаты.
- Просмотр истории покупок и личной библиотеки.
- Скачивание приобретённых продуктов.
- Добавление, редактирование и удаление собственных отзывов.

### Участники проектов

Любой активный аккаунт может создать проект (черновик продукта) и стать его владельцем. Один аккаунт может участвовать в нескольких проектах с различными полномочиями. Владелец приглашает зарегистрированных пользователей, назначает роли и дополнительные разрешения, отзывает доступ и передаёт владение.

### Администратор платформы

- Управление аккаунтами, справочниками, каталогом и отзывами.
- Модерация продуктов и дистрибутивов, просмотр заказов и общей статистики.
- Административные операции выполняются через отдельный API и журналируются при изменении проектных прав.

### Матрица прав доступа

Глобальные роли: `user`, `admin`. Проектные роли `developer` и `publisher` являются наборами разрешений; их можно совмещать. Владелец (`owner`) определяется полем `products.owner_user_id` и имеет все проектные права.

| Разрешение                        | Owner | Developer | Publisher |
| --------------------------------- | ----- | --------- | --------- |
| `edit_metadata` — карточка        | ✓     | ✓         | ✓         |
| `manage_images` — изображения     | ✓     | ✓         | ✓         |
| `edit_requirements` — требования  | ✓     | ✓         | —         |
| `upload_builds` — загрузка файлов | ✓     | ✓         | —         |
| `manage_versions` — версии        | ✓     | ✓         | —         |
| `manage_prices` — цены            | ✓     | —         | ✓         |
| `manage_discounts` — скидки       | ✓     | —         | ✓         |
| `view_sales` — статистика         | ✓     | —         | ✓         |
| `submit_review` — модерация       | ✓     | —         | ✓         |
| `manage_members` — команда        | ✓     | —         | —         |
| Архивирование и передача владения | ✓     | —         | —         |

Итоговые разрешения участника — объединение разрешений назначенных ролей и индивидуальных дополнительных разрешений. `manage_members` зарезервировано за владельцем и не делегируется в первой версии. Для удаления права, полученного через роль, необходимо снять соответствующую роль. Все участники сохраняют обычные возможности покупателя. Администратор платформы имеет отдельные административные полномочия; проектные права не дают глобального доступа.

## Математика и искусственный интеллект

Поиск и рекомендации запланированы в модуле `Catalog`. Одна предобученная многоязычная нейросеть будет преобразовывать название и описание продукта в **эмбеддинг** — числовой вектор, который передаёт смысл текста. Приложение использует эти векторы в трёх сценариях.

| Сценарий | С чем сравниваем продукты каталога |
| --- | --- |
| Семантический поиск | С вектором запроса, например «спокойная игра про строительство городов» |
| Похожие продукты | С вектором открытой карточки, её категориями и поддерживаемыми платформами |
| Персональные рекомендации | С вектором интересов конкретного пользователя |

Модель будет работать локально. При публикации карточки сервер сохранит вектор в PostgreSQL. При изменении текста или версии модели потребуется пересчёт. В выдачу попадут только опубликованные продукты с актуальными векторами той же модели. Обычный поиск по названию останется доступен независимо от модели.

### Как сравниваются продукты

Для двух ненулевых векторов $A$ и $B$ косинусное сходство определяется через скалярное произведение и длины векторов.

$$
c(A,B)=\frac{A\cdot B}{\lVert A\rVert\,\lVert B\rVert}
$$

При семантическом поиске сервер кодирует запрос той же моделью и сортирует продукты по убыванию $c$. Для подбора похожих продуктов он дополнительно сравнивает два множества категорий (жанров и тегов) и два множества платформ из системных требований. Для каждой пары множеств применяется коэффициент Жаккара.

$$
J(X,Y)=\frac{|X\cap Y|}{|X\cup Y|}
$$

Например, у двух игр с тремя тегами у каждой могут быть два общих тега. Тогда в объединении четыре тега, а сходство равно $2/4=0{,}5$.

Сервер исключает сам продукт и сравнивает игры с играми, а программы с программами. Чтобы объединить три показателя, косинусное сходство переводится из диапазона $[-1,1]$ в $[0,1]$. Начальные веса для текста, категорий и платформ составляют 60%, 30% и 10%.

$$
S=0{,}6\frac{1+c}{2}+0{,}3J_{categories}+0{,}1J_{platforms}
$$

Если у обеих карточек соответствующее множество пусто, этот критерий пропускается. Итог делится на сумму весов оставшихся критериев.

### Как формируются персональные рекомендации

Сервер получает идентификаторы приобретённых продуктов через публичный контракт `Distribution`. Список желаемого и оценки хранятся в `Catalog`. Для каждого продукта выбирается один вес по наиболее информативному действию.

| Действие | Начальный вес |
| --- | ---: |
| Добавление в желаемое без покупки | 1 |
| Покупка без оценки | 3 |
| Оценка 4 из 5 | 4 |
| Оценка 5 из 5 | 5 |

Оценка имеет приоритет над покупкой. Продукты с оценкой от 1 до 3 не участвуют в профиле. Для каждого типа продукта сервер вычисляет взвешенное среднее нормированных векторов $V_i$ с весами $w_i$.

$$
P_u=\frac{\sum_i w_i V_i}{\sum_i w_i}
$$

Например, если пользователь поставил одной игре 5 и добавил вторую в желаемое, его профиль равен $(5V_1+V_2)/6$. Далее сервер сравнивает профиль с векторами доступных продуктов по косинусному сходству. Уже приобретённые продукты исключаются. Если профиль пуст или равен нулю, пользователь получает подборку по сглаженному рейтингу.

### Рейтинг с учётом числа отзывов

В карточке будут показаны средняя оценка $R$ и число видимых отзывов $v$. Для сортировки применяется байесовское сглаживание, чтобы несколько высоких оценок не давали новому продукту чрезмерного преимущества.

$$
WR=\frac{vR+mC}{v+m}
$$

Здесь $C$ — средняя оценка по всем видимым отзывам опубликованных продуктов, а $m$ — вес этой средней (начальное значение 50). Чем больше отзывов, тем ближе результат к собственной средней оценке продукта. При отсутствии отзывов у продукта используется $C$. Если отзывов нет во всём каталоге, порядок определяется по идентификатору.

### Проектные права и стоимость заказа

- **Теория множеств.** Для конкретного продукта сервер объединяет разрешения назначенных ролей и дополнительные разрешения участника. Действие разрешено, если его код входит в полученное множество. Правила владельца и администратора описаны в [матрице прав](#матрица-прав-доступа).
- **Проценты и суммирование.** При базовой цене $p_i$ и скидке $d_i$ в процентах сервер вычисляет $p_i(1-d_i/100)$ и округляет до копеек. Сумма заказа равна сумме зафиксированных цен позиций. Расчёты выполняются в `Decimal`, суммы хранятся в `NUMERIC(12,2)`.

## Технологический стек

| Компонент                | Технология                                            |
| ------------------------ | ----------------------------------------------------- |
| Язык                     | Python 3.12+                                          |
| REST API                 | FastAPI, Uvicorn                                      |
| СУБД                     | PostgreSQL                                            |
| Доступ к данным          | SQLAlchemy 2.0, Psycopg 3, параметризованный SQL      |
| Миграции                 | Alembic                                               |
| Валидация и конфигурация | Pydantic 2, Pydantic Settings                         |
| Авторизация              | PyJWT, JWT (HS256), pwdlib, Argon2                    |
| Векторы и вычисления (план) | Sentence Transformers, PyTorch, NumPy              |
| Статика                  | FastAPI StaticFiles                                   |
| Файлы                    | python-multipart, локальное хранилище, Docker volumes |
| Frontend                 | HTML5, CSS3, JavaScript, Fetch API                    |
| Документация             | OpenAPI, Swagger UI, Mermaid                          |
| Тесты                    | Pytest, HTTPX, pytest-cov                             |
| Качество кода            | Ruff                                                  |
| Инфраструктура           | Docker, Docker Compose                                |
| Контроль версий и CI     | Git, GitHub, GitHub Actions                           |

## Архитектура

Модульный монолит: одно приложение FastAPI, один процесс развёртывания (с возможностью нескольких workers), одна база PostgreSQL и единая история миграций Alembic. Пять предметных модуля имеют собственные модели, репозитории, сервисы и API.

```mermaid
flowchart TD
    UI[HTML / CSS / JavaScript] --> API[FastAPI /api/v1]
    API --> I[Identity]
    API --> C[Catalog]
    API --> P[Projects]
    API --> O[Commerce]
    API --> D[Distribution]
    O -->|Контракт каталога| C
    O -->|Выдача лицензий| D
    C -->|Проверка владения| D
    D -->|Проверка проектных прав| P
    C -->|Проверка проектных прав| P
    O -->|Проверка доступа к статистике| P
    P --> DB
    I --> DB[(PostgreSQL)]
    C --> DB
    O --> DB
    D --> DB
    D --> FS[Закрытое файловое хранилище]
```

| Модуль       | Ответственность                                          |
| ------------ | -------------------------------------------------------- |
| Identity     | Аккаунты, глобальные роли, авторизация                   |
| Catalog      | Продукты, справочники, модерация, отзывы, wishlist, поиск и рекомендации |
| Projects     | Команды, приглашения, проектные роли, разрешения и аудит |
| Commerce     | Корзина, заказы, оплата, аналитика                       |
| Distribution | Лицензии, библиотека, версии и скачивание                |

Слои внутри модуля: API → Services → Repositories → SQLAlchemy → PostgreSQL. Pydantic-схемы отделены от ORM-моделей. Модули взаимодействуют через публичные контракты и сервисы, а не через чужие репозитории. Общая SQLAlchemy Session позволяет выполнять покупку и выдачу лицензий в одной транзакции. Репозитории не выполняют самостоятельный commit.

## Структура проекта

План целевой структуры:

```text
game-store/
├── .github/workflows/ci.yml
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/                 # config, security, exceptions, logging
│   │   ├── db/                   # base, session, mixins
│   │   ├── api/                  # общий router, dependencies, error handlers
│   │   ├── modules/
│   │   │   ├── identity/
│   │   │   │   ├── models/       # user, refresh_token
│   │   │   │   ├── schemas/
│   │   │   │   ├── repositories/
│   │   │   │   ├── services/
│   │   │   │   ├── routers/
│   │   │   │   └── contracts.py
│   │   │   ├── catalog/          # аналогичные слои: products, partners, reviews
│   │   │   ├── projects/         # members, roles, permissions, invitations, audit
│   │   │   ├── commerce/         # аналогичные слои: cart, orders, payments, stats
│   │   │   └── distribution/     # аналогичные слои: library, files, downloads
│   │   └── shared/               # общие типы, пагинация, файловые утилиты
│   ├── migrations/versions/
│   ├── tests/
│   │   ├── unit/
│   │   ├── integration/
│   │   └── e2e/
│   ├── scripts/                  # seed.py, create_admin.py
│   ├── alembic.ini
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   └── Dockerfile
├── frontend/                     # HTML, CSS, JS, кабинет проектов и admin
├── storage/
│   ├── images/
│   └── distributions/
├── docs/                         # architecture, database, api, roadmap
├── .env.example
├── .gitignore
├── .dockerignore
├── .editorconfig
├── docker-compose.yml
├── pyproject.toml
├── CHANGELOG.md
└── README.md
```

## База данных

Одна база `game_store` с пятью схемами PostgreSQL: `identity`, `catalog`, `projects`, `commerce`, `distribution`. Между схемами используются обычные внешние ключи. Все модели входят в единый SQLAlchemy MetaData; Alembic настроен на include_schemas=True.

Типы: BIGINT для идентификаторов, NUMERIC(12,2) для денег, TIMESTAMPTZ для времени. Денежные расчёты выполняются через Decimal. Валюта демонстрации — RUB.

### Identity — identity

| Таблица          | Поля и ключи                                                                                      |
| ---------------- | ------------------------------------------------------------------------------------------------- |
| `users`          | id PK, username UQ, email UQ, password_hash, role (user/admin), is_active, created_at, updated_at |
| `refresh_tokens` | id PK, user_id FK, token_hash UQ, expires_at, revoked_at, created_at                              |

### Catalog — catalog

| Таблица               | Поля и ключи                                                                                                                                                                                                              |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `developers`          | id PK, name UQ, description, website                                                                                                                                                                                      |
| `publishers`          | id PK, name UQ, description, website                                                                                                                                                                                      |
| `categories`          | id PK, name UQ, slug UQ, description                                                                                                                                                                                      |
| `products`            | id PK, owner_user_id FK, title, slug UQ, description, product_type, developer_id FK NULL, publisher_id FK NULL, price, discount_percent, release_date, age_rating, status, moderation_reason NULL, created_at, updated_at |
| `product_categories`  | product_id FK, category_id FK; составной PK                                                                                                                                                                               |
| `product_embeddings` | product_id PK FK, model_version, text_hash, embedding REAL[], updated_at |
| `system_requirements` | id PK, product_id FK, requirement_type, platform, os, processor, memory_mb, graphics, storage_mb, additional_notes                                                                                                        |
| `product_images`      | id PK, product_id FK, file_path, image_type, sort_order, created_at                                                                                                                                                       |
| `reviews`             | id PK, user_id FK, product_id FK, rating, content, is_visible, created_at, updated_at                                                                                                                                     |
| `wishlist_items`      | id PK, user_id FK, product_id FK, added_at                                                                                                                                                                                |

### Projects — projects

| Таблица                      | Поля и ключи                                                                                              |
| ---------------------------- | --------------------------------------------------------------------------------------------------------- |
| `project_members`            | id PK, product_id FK, user_id FK, joined_at; UQ(product_id, user_id)                                      |
| `project_roles`              | id PK, code UQ (developer/publisher)                                                                      |
| `project_permissions`        | id PK, code UQ                                                                                            |
| `project_member_roles`       | member_id FK, role_id FK; составной PK                                                                    |
| `project_role_permissions`   | role_id FK, permission_id FK; составной PK                                                                |
| `project_member_permissions` | member_id FK, permission_id FK; составной PK                                                              |
| `project_invitations`        | id PK, product_id FK, invited_user_id FK, invited_by FK, status, expires_at, created_at, resolved_at NULL |
| `project_invitation_roles`   | invitation_id FK, role_id FK; составной PK                                                                |
| `project_audit_logs`         | id PK, product_id FK, actor_user_id FK, action, details JSONB, created_at                                 |

Справочники ролей и разрешений заполняются миграцией. Владелец также является участником проекта; его полномочия определяются владельцем продукта, а не строкой в project_member_roles.

### Commerce — commerce

| Таблица       | Поля и ключи                                                                                    |
| ------------- | ----------------------------------------------------------------------------------------------- |
| `carts`       | id PK, user_id FK UQ, created_at, updated_at                                                    |
| `cart_items`  | id PK, cart_id FK, product_id FK, added_at                                                      |
| `orders`      | id PK, user_id FK, status, total_amount, currency, idempotency_key, created_at, updated_at      |
| `order_items` | id PK, order_id FK, product_id FK, product_title, original_price, discount_percent, final_price |
| `payments`    | id PK, order_id FK, amount, payment_method, status, transaction_id UQ, idempotency_key, created_at, completed_at |

### Distribution — distribution

| Таблица         | Поля и ключи                                                                                                        |
| --------------- | ------------------------------------------------------------------------------------------------------------------- |
| `library_items` | id PK, user_id FK, product_id FK, order_item_id FK UQ, acquired_at                                                  |
| `product_files` | id PK, product_id FK, version, platform, file_name, file_path UQ, file_size, checksum_sha256, is_active, created_at |
| `download_logs` | id PK, user_id FK, product_file_id FK, requested_at                                                                 |

PK — первичный ключ, FK — внешний ключ, UQ — уникальность. Всего предусмотрено 28 таблиц.

### ER-диаграмма

На диаграмме показаны связи всех предметных модулей.

```mermaid
erDiagram
    USERS ||--o{ REFRESH_TOKENS : owns
    USERS ||--o{ PRODUCTS : owns
    USERS ||--o{ PROJECT_MEMBERS : joins
    PRODUCTS ||--o{ PROJECT_MEMBERS : contains
    PROJECT_MEMBERS ||--o{ PROJECT_MEMBER_ROLES : receives
    PROJECT_ROLES ||--o{ PROJECT_MEMBER_ROLES : assigned
    PROJECT_ROLES ||--o{ PROJECT_ROLE_PERMISSIONS : contains
    PROJECT_PERMISSIONS ||--o{ PROJECT_ROLE_PERMISSIONS : defines
    PROJECT_MEMBERS ||--o{ PROJECT_MEMBER_PERMISSIONS : receives
    PROJECT_PERMISSIONS ||--o{ PROJECT_MEMBER_PERMISSIONS : grants
    PRODUCTS ||--o{ PROJECT_INVITATIONS : has
    USERS ||--o{ PROJECT_INVITATIONS : receives
    PROJECT_INVITATIONS ||--o{ PROJECT_INVITATION_ROLES : proposes
    PROJECT_ROLES ||--o{ PROJECT_INVITATION_ROLES : assigned
    PRODUCTS ||--o{ PROJECT_AUDIT_LOGS : records
    USERS ||--o{ PROJECT_AUDIT_LOGS : acts
    DEVELOPERS |o--o{ PRODUCTS : develops
    PUBLISHERS |o--o{ PRODUCTS : publishes
    PRODUCTS ||--o{ PRODUCT_CATEGORIES : classified
    CATEGORIES ||--o{ PRODUCT_CATEGORIES : contains
    PRODUCTS ||--o| PRODUCT_EMBEDDINGS : encoded
    PRODUCTS ||--o{ SYSTEM_REQUIREMENTS : requires
    PRODUCTS ||--o{ PRODUCT_IMAGES : displays
    PRODUCTS ||--o{ REVIEWS : receives
    PRODUCTS ||--o{ WISHLIST_ITEMS : saved
    CARTS ||--o{ CART_ITEMS : contains
    ORDERS ||--|{ ORDER_ITEMS : contains
    ORDERS ||--o{ PAYMENTS : attempts
    PRODUCT_FILES ||--o{ DOWNLOAD_LOGS : requested
    USERS ||--o{ CARTS : owns
    USERS ||--o{ ORDERS : places
    USERS ||--o{ REVIEWS : writes
    USERS ||--o{ WISHLIST_ITEMS : saves
    USERS ||--o{ LIBRARY_ITEMS : owns
    USERS ||--o{ DOWNLOAD_LOGS : requests
    PRODUCTS ||--o{ CART_ITEMS : contains
    PRODUCTS ||--o{ ORDER_ITEMS : purchased
    PRODUCTS ||--o{ LIBRARY_ITEMS : grants
    PRODUCTS ||--o{ PRODUCT_FILES : distributes
    ORDER_ITEMS ||--o| LIBRARY_ITEMS : grants
    LIBRARY_ITEMS {
        bigint id PK
        bigint user_id
        bigint product_id
        bigint order_item_id UK
    }
```

Внешние ключи между схемами задаются с квалифицированными именами таблиц.

### Основные бизнес-правила

- Уникальность пары пользователь–продукт в библиотеке, отзывах и wishlist; уникальность пары корзина–продукт в cart_items.
- Цена неотрицательна, скидка 0–100%, оценка 1–5. Ограничения CHECK и NOT NULL задаются миграциями.
- Статусы продукта: draft, pending_review, rejected, published, archived; заказа: pending, paid, cancelled; оплаты: pending, succeeded, failed.
- Любой активный пользователь может создать черновик; продукт и членство владельца создаются атомарно. У проекта ровно один владелец. Передача владения существующему участнику выполняется атомарно; прежний владелец остаётся обычным участником без автоматически выданных прав.
- Приглашения адресуются зарегистрированным пользователям; статусы pending, accepted, declined, revoked, expired. Не более одного ожидающего приглашения на пару продукт–пользователь. Принятие приглашения и назначение ролей выполняются в одной транзакции с блокировкой приглашения.
- Только владелец назначает роли и дополнительные разрешения, исключает участников и передаёт владение. Нельзя исключить владельца или повысить собственные полномочия. Изменения членства и прав журналируются.
- Права проверяются по БД для каждого запроса и конкретного product_id, не хранятся в JWT. Отзыв действует со следующего запроса. Для изменения прав и передачи владения используются блокировки записи проекта.
- Справочники developers и publishers содержат публичные названия студий и издателей, не определяют доступ. Издатель необязателен; несколько участников могут иметь роль publisher независимо от публичного названия издателя.

- Публикация и существенные изменения карточки или дистрибутива требуют модерации; до повторного одобрения продукт недоступен для новых покупок, ранее одобренные файлы остаются доступны владельцам. Новые файлы активирует администратор.
- Статистика партнёров ограничена разрешёнными product_id; без персональных данных покупателей и без расчёта выплат.
- Покупка доступна только для опубликованных продуктов. Цена и название фиксируются в order_items при оформлении. Сумма рассчитывается сервером.
- Повторная покупка исключается проверкой библиотеки и уникальностью (user_id, product_id). При оплате блокируется запись пользователя, затем заказ; владение проверяется повторно. При конфликте заказ не оплачивается. Неоплаченный заказ можно отменить.
- Не более одной успешной оплаты на заказ (частичный уникальный индекс). Повторные запросы оформления используют ключ идемпотентности, повторная оплата уже оплаченного заказа возвращает сохранённый результат.
- Отзыв разрешён только владельцу продукта. Архивирование не уничтожает историю покупок и права существующих владельцев.
- Скачивание требует активной учётной записи, права владения и доступного файла. Дистрибутивы не публикуются как статические ресурсы.

## Взаимодействие модулей

### Управление проектом

```mermaid
sequenceDiagram
    participant U as Владелец
    participant P as Projects
    participant C as Catalog
    participant M as Участник
    U->>P: Создать проект
    P->>C: Создать черновик с владельцем
    P->>P: Создать членство в той же транзакции
    U->>P: Пригласить с ролями developer и publisher
    M->>P: Принять приглашение
    P->>P: Создать членство и роли атомарно
    M->>C: Изменить цену
    C->>P: Проверить manage_prices для продукта
    P-->>C: Разрешено
```

### Покупка продукта

```mermaid
sequenceDiagram
    participant U as Пользователь
    participant O as Commerce
    participant C as Catalog
    participant D as Distribution
    participant DB as PostgreSQL
    U->>O: Создать заказ
    O->>C: Проверить продукты и цены
    O->>DB: Сохранить заказ и снимки цен
    U->>O: Оплатить заказ (mock)
    O->>DB: Начать транзакцию и блокировки
    O->>D: Проверить владение и выдать лицензии
    D->>DB: Добавить library_items в той же Session
    O->>DB: Оплата, статус paid, очистка купленных позиций
    O->>DB: COMMIT
    O-->>U: Успешная покупка
```

При ошибке выполняется rollback всей транзакции. Неуспешная имитация оплаты фиксируется отдельно без выдачи лицензий. Повторный запрос оплаты возвращает сохранённый результат. Ключ идемпотентности заказа уникален в пределах пользователя. Проверка доступности товара повторяется перед оплатой; цена берётся из снимка заказа. RabbitMQ, HTTP-вызовы между модулями и распределённые транзакции не требуются.

#### Пример покупки в v0.4.0

Все запросы выполняются с access-токеном покупателя. В примере продукт 15 опубликован, а 42 — идентификатор, полученный при оформлении заказа.

| Запрос | Тело JSON | Результат |
|---|---|---|
| `POST /api/v1/cart/items` | `{"product_id":15}` | Корзина с актуальной суммой в RUB |
| `POST /api/v1/orders` | `{"idempotency_key":"checkout-1"}` | Заказ со статусом `pending` и снимками цен |
| `POST /api/v1/orders/42/payments` | `{"idempotency_key":"attempt-1","payment_method":"mock_decline"}` | Учебный отказ, попытка получает статус `failed` |
| `POST /api/v1/orders/42/payments` | `{"idempotency_key":"attempt-2","payment_method":"mock"}` | Попытка получает статус `succeeded`, заказ переходит в `paid` |
| `GET /api/v1/library/15` | — | После покупки поле `owned` равно `true` |

Для повторной отправки того же запроса сохраните ключ. Для новой операции создайте новый ключ, например UUID. У попытки оплаты ключ уникален в пределах заказа. Повтор с другим способом оплаты и прежним ключом возвращает HTTP 409. После успешной оплаты новый ключ возвращает сохранённый успешный платёж. Имитация не обращается в банк.

Корзина сохраняется до оплаты. Снятые с публикации позиции помечаются как недоступные и исключаются из суммы. Перед оформлением их нужно удалить. Успешная оплата удаляет только купленные позиции. Товары, добавленные позже, остаются в корзине. Проверить историю попыток можно через `GET /api/v1/orders/42/payments`.

### Публикация и скачивание

Пользователь создаёт черновик и приглашает команду. Участники с upload_builds загружают файлы, а владелец или участник с submit_review отправляет продукт на модерацию. Администратор одобряет карточку и активирует проверенные файлы. Distribution проверяет проектные права через контракт Projects. При скачивании проверяются активность аккаунта, лицензия и доступность файла; путь формируется сервером. Запись журнала означает запрос на скачивание, а не подтверждение полной передачи файла.

#### Пример работы со сборками в v0.5.0

Для демонстрации создайте небольшой ZIP со своим текстовым файлом. По умолчанию сервер хранит сборки в `.local/storage/builds`. Переменная `STORAGE_ROOT` задаёт корень хранилища, `MAX_BUILD_BYTES` задаёт лимит файла в байтах (по умолчанию 536870912, или 512 МиБ). Процесс backend должен иметь доступ на чтение и запись. При переносе проекта сохраните и базу данных, и содержимое хранилища.

1. В Swagger авторизуйтесь как владелец проекта или участник с правом `upload_builds`. Вызовите `POST /api/v1/projects/{id}/files` с полями формы `file`, `version=1.0.0`, `platform=windows`. Сохраните полученные `id` файла и `checksum_sha256`.
2. Заполните карточку и отправьте её через `POST /api/v1/projects/{id}/submit-review`. Новая загрузка во время модерации или после публикации возвращает карточку в черновики.
3. Администратор видит историю через `GET /api/v1/admin/products/{id}/files`. После проверки сборки вызовите `PATCH /api/v1/admin/files/{file_id}` с телом `{"is_active":true}`, затем `POST /api/v1/admin/products/{id}/publish`. Для публикации нужна хотя бы одна активная сборка.
4. После покупки запросите `GET /api/v1/library/{product_id}/files?platform=windows` с токеном покупателя. Скачайте выбранный архив через `GET /api/v1/downloads/{file_id}`. Сравните результат `Get-FileHash -Algorithm SHA256 -LiteralPath .\demo.zip` с контрольной суммой выбранной версии, подставив путь к скачанному архиву.
5. Участник с `manage_versions` может отключить сборку через `PATCH /api/v1/projects/{id}/files/{file_id}` с телом `{"is_active":false}`. Последнюю активную сборку опубликованного продукта можно отключить только с возвратом карточки в черновики. Приобретённые лицензии сохраняются.

Версия уникальна в пределах продукта и платформы. Платформа приводится к нижнему регистру. Возможны несколько активных версий. Сервер проверяет признаки ZIP и контрольную сумму, не распаковывает и не запускает содержимое. Одобрение администратором предполагает отдельную проверку содержимого. Журнал учитывает авторизованные запросы до отправки файла, включая повторные запросы.

## REST API

Публичный префикс: `/api/v1`. Маршрутизаторы модулей подключаются к единому приложению FastAPI. Внутренние контракты реализуются Python-интерфейсами.

| Модуль       | Метод          | Путь (без префикса)                                         | Назначение                                                               |
| ------------ | -------------- | ----------------------------------------------------------- | ------------------------------------------------------------------------ |
| Identity     | POST           | `/auth/register`                                            | Регистрация                                                              |
| Identity     | POST           | `/auth/login`                                               | Вход                                                                     |
| Identity     | POST           | `/auth/refresh`                                             | Обновление токена                                                        |
| Identity     | POST           | `/auth/logout`                                              | Выход                                                                    |
| Identity     | GET / PATCH    | `/users/me`                                                 | Профиль                                                                  |
| Identity     | POST           | `/users/me/password`                                        | Пароль                                                                   |
| Identity     | GET / PATCH    | `/admin/users[/{id}]`                                       | Управление аккаунтами                                                    |
| Projects     | POST / GET     | `/projects`                                                 | Создать проект / мои проекты                                             |
| Projects     | GET            | `/projects/{id}`                                            | Просмотр проекта участником                                              |
| Catalog      | PATCH          | `/projects/{id}`                                            | Карточка, цены, требования с отдельными проверками прав для каждого поля |
| Projects     | GET            | `/projects/{id}/members`                                    | Участники                                                                |
| Projects     | POST / GET     | `/projects/{id}/invitations`                                | Приглашения проекта                                                      |
| Projects     | GET            | `/invitations`                                              | Входящие приглашения                                                     |
| Projects     | POST           | `/invitations/{id}/accept`                                  | Принять                                                                  |
| Projects     | POST           | `/invitations/{id}/decline`                                 | Отклонить                                                                |
| Projects     | DELETE         | `/invitations/{id}`                                         | Отозвать                                                                 |
| Projects     | PATCH          | `/projects/{id}/members/{user_id}/roles`                    | Назначить роли                                                           |
| Projects     | PATCH          | `/projects/{id}/members/{user_id}/permissions`              | Дополнительные права                                                     |
| Projects     | DELETE         | `/projects/{id}/members/{user_id}`                          | Исключить участника                                                      |
| Projects     | GET            | `/projects/{id}/permissions/me`                             | Текущие права                                                            |
| Projects     | GET            | `/projects/{id}/audit-logs`                                 | Аудит владельцем                                                         |
| Projects     | POST           | `/projects/{id}/transfer-ownership`                         | Передать владение                                                        |
| Catalog      | POST           | `/projects/{id}/submit-review`                              | Отправить на модерацию                                                   |
| Catalog      | POST           | `/projects/{id}/archive`                                    | Архивировать владельцем                                                  |
| Catalog      | POST / DELETE  | `/projects/{id}/images`, `/projects/{id}/images/{image_id}` | Изображения                                                              |
| Commerce     | GET            | `/projects/{id}/statistics`                                 | Статистика с view_sales                                                  |
| Distribution | POST           | `/projects/{id}/files`                                      | Загрузка с upload_builds                                                 |
| Distribution | GET            | `/projects/{id}/files`                                      | История сборок с manage_versions                                        |
| Distribution | GET            | `/admin/products/{id}/files`                                | Все версии продукта для модерации                                       |
| Distribution | PATCH          | `/projects/{id}/files/{file_id}`                            | Версии с manage_versions                                                 |
| Catalog      | POST           | `/admin/products/{id}/reject`                               | Отклонение с причиной                                                    |
| Catalog      | GET            | `/products/search/semantic?q=...` | Поиск по смыслу запроса |
| Catalog      | GET            | `/products/{id}/similar` | Похожие продукты того же типа |
| Catalog      | GET            | `/recommendations/me` | Персональная подборка текущего пользователя |
| Catalog      | GET            | `/products`                                                 | Каталог, фильтры, поиск                                                  |
| Catalog      | GET            | `/products/{id}`                                            | Карточка                                                                 |
| Catalog      | GET            | `/categories, /developers, /publishers`                     | Справочники                                                              |
| Catalog      | GET / POST     | `/products/{id}/reviews`                                    | Отзывы                                                                   |
| Catalog      | PATCH / DELETE | `/reviews/{id}`                                             | Свой отзыв                                                               |
| Catalog      | GET            | `/wishlist`                                                 | Список желаемого                                                         |
| Catalog      | POST           | `/wishlist/items`                                           | Добавление                                                               |
| Catalog      | DELETE         | `/wishlist/items/{product_id}`                              | Удаление                                                                 |
| Catalog      | GET / POST     | `/admin/products`                                           | Управление каталогом                                                     |
| Catalog      | PATCH          | `/admin/products/{id}`                                      | Редактирование                                                           |
| Catalog      | POST           | `/admin/products/{id}/publish, /archive`                    | Статус продукта                                                          |
| Catalog      | POST           | `/admin/products/{id}/images`                               | Загрузка изображений                                                     |
| Catalog      | DELETE         | `/admin/images/{id}`                                        | Удаление изображения                                                     |
| Catalog      | CRUD           | `/admin/categories, /admin/developers, /admin/publishers`   | Справочники                                                              |
| Catalog      | PATCH          | `/admin/reviews/{id}`                                       | Модерация                                                                |
| Commerce     | GET / DELETE   | `/cart`                                                     | Просмотр и очистка                                                       |
| Commerce     | POST           | `/cart/items`                                               | Добавление                                                               |
| Commerce     | DELETE         | `/cart/items/{product_id}`                                  | Удаление                                                                 |
| Commerce     | GET / POST     | `/orders`                                                   | История и оформление                                                     |
| Commerce     | GET            | `/orders/{id}`                                              | Детали                                                                   |
| Commerce     | POST           | `/orders/{id}/cancel`                                       | Отмена                                                                   |
| Commerce     | GET / POST     | `/orders/{id}/payments`                                     | Попытки оплаты                                                           |
| Commerce     | GET            | `/admin/orders`                                             | Все заказы                                                               |
| Commerce     | GET            | `/admin/statistics/summary, /sales, /top-products`          | Статистика                                                               |
| Distribution | GET            | `/library`                                                  | Библиотека                                                               |
| Distribution | GET            | `/library/{product_id}`                                     | Право владения                                                           |
| Distribution | GET            | `/library/{product_id}/files`                               | Версии                                                                   |
| Distribution | GET            | `/downloads/{file_id}`                                      | Скачивание                                                               |
| Distribution | POST           | `/admin/products/{id}/files`                                | Загрузка                                                                 |
| Distribution | PATCH          | `/admin/files/{id}`                                         | Управление файлом                                                        |

## Запуск проекта

Команды являются целевыми и будут проверены после реализации инфраструктуры.

### Локально

Требования: Python 3.12+, PostgreSQL, Git. Создать базу `game_store` и пользователя с правами на её схемы. Скопировать `.env.example` в `.env` и заполнить `DATABASE_URL`, `JWT_SECRET`, пути хранилища. Секреты не коммитить.

```bash
# Из корня репозитория
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1

# Запуск из backend
cd backend
& ..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload

# Далее планируемые
alembic upgrade head
uvicorn app.main:app --reload
```

Swagger: http://localhost:8000/docs. Frontend: http://localhost:8000/.

### Docker Compose

```bash
docker compose up -d db
docker compose run --rm backend alembic upgrade head
docker compose up -d --build backend
```

### Миграции

```bash
cd backend
alembic revision --autogenerate -m "add product model"
alembic upgrade head
alembic downgrade -1
```

Проверять сгенерированные миграции вручную; первая миграция создаёт схемы PostgreSQL. Не использовать create_all вместо миграций.

## Тестирование

- Unit: цены, пароли, правила ролей, переходы статусов.
- Integration: REST API и отдельная тестовая PostgreSQL, миграции, ограничения, транзакции.
- E2E: создание проекта, приглашение, совмещение ролей, публикация, покупка и скачивание.
- Security: доступ к чужим продуктам, заказам и файлам, отзыв ролей, подмена цены, path traversal.
- Конкурентные тесты: повторная оплата, выдача лицензий, параллельное принятие приглашений и передача владения.

```bash
cd backend
pytest --cov=app
ruff check .
ruff format --check .
```

## Безопасность

Пароли хешируются Argon2; короткоживущий JWT access token, refresh token с ротацией и отзывом, HttpOnly cookie для refresh и защита cookie-запросов от CSRF. Актуальные роли и активность проверяются на сервере. Глобальный RBAC дополняется проектными разрешениями, проверкой принадлежности каждого ресурса и запретом повышения собственных полномочий. Параметризованный SQL, валидация входных данных, лимиты загрузки, закрытое хранилище, HTTPS вне локальной среды. В логах отсутствуют пароли и токены.

## Организация разработки

Упрощённый Git Flow: `main` — стабильные версии, `develop` — интеграция, `feature/*`, `fix/*`, `test/*`, `docs/*`, `refactor/*` — рабочие ветки. Каждый этап реализуется в отдельной ветке с небольшими логически завершёнными коммитами. Pull Request направляется в develop; merge commit сохраняет историю. Релизы отмечаются тегами.

```bash
git switch develop
git switch -c feature/identity-registration
# Реализация и тестирование
git add <changed-files>
git commit -m "feat(identity): implement registration"
git push -u origin feature/identity-registration
```

Conventional Commits: `feat`, `fix`, `docs`, `test`, `refactor`, `build`, `ci`, `chore`, `perf`. Scope отражает модуль или инфраструктурный компонент.

## Ограничения проекта

Учебная система с имитацией оплаты, одной валютой и локальным файловым хранилищем. Не предусмотрены распределение выручки, выплаты партнёрам, юридическая проверка издательских договоров, юридические лица и корпоративные партнёрские аккаунты, реальные платежи, возвраты, DRM, игровой лаунчер, Kubernetes, полноценная высокая доступность и промышленная инфраструктура мониторинга.
