# База данных Game Store

Состояние после миграции `6dc447e10859`. Пять схем содержат 29 прикладных таблиц. Служебная таблица Alembic в подсчёт не входит. [История миграций](../backend/migrations/versions/) едина для всех схем.

## Как читать схему

Диаграммы сгруппированы по схеме дочерней таблицы. Внешние связи ведут к таблицам других модулей. Поле на линии принадлежит дочерней таблице. Один и тот же родитель может встречаться на нескольких диаграммах. В таблицах ниже знак ? после типа означает, что допустим NULL.

## Какие гарантии даёт база

| Сценарий | Ограничение |
| --- | --- |
| Передача проекта | Владелец указан в `catalog.products.owner_user_id`. Пара продукт / участник уникальна в `projects.project_members`. Сервис проверяет членство нового владельца. |
| Приглашение | Частичный индекс `uq_pending_invitation` запрещает два открытых приглашения одному пользователю в один проект. История ответов остаётся. |
| Оформление | Ключ заказа уникален в пределах пользователя. Проверка позиции заказа связывает итоговую цену со снимком исходной цены и скидкой. |
| Оплата | Ключ попытки уникален в пределах заказа. Частичный индекс `uq_successful_payment` допускает несколько отказов и только один успех. |
| Выдача лицензии | В библиотеке уникальны и позиция заказа, и пара пользователь / продукт. |
| Векторный поиск | Первичный ключ эмбеддинга совпадает с ID продукта. Версия модели и хеш текста позволяют выявить устаревший вектор. |

## identity (2)

```mermaid
erDiagram
    users ||--o{ refresh_tokens : user_id
    users
```

### refresh_tokens

`id integer`, `user_id integer`, `token_hash varchar(64)`, `expires_at timestamp with time zone`, `revoked_at timestamp with time zone?`, `created_at timestamp with time zone`

- PK: `id`
- UNIQUE: `token_hash`
- Индекс `ix_identity_refresh_tokens_user_id (user_id)`

### users

`id integer`, `username varchar(64)`, `email varchar(254)`, `password_hash text`, `role varchar(5)`, `is_active boolean`, `created_at timestamp with time zone`, `updated_at timestamp with time zone`

- PK: `id`
- UNIQUE: `email`
- UNIQUE: `username`
- CHECK: `role::text = ANY (ARRAY['user'::character varying, 'admin'::character varying]::text[])`

## catalog (10)

```mermaid
erDiagram
    categories
    developers
    categories ||--o{ product_categories : category_id
    products ||--o{ product_categories : product_id
    products ||--o| product_embeddings : product_id
    products ||--o{ product_images : product_id
    developers |o--o{ products : developer_id
    users ||--o{ products : owner_user_id
    publishers |o--o{ products : publisher_id
    publishers
    products ||--o{ reviews : product_id
    users ||--o{ reviews : user_id
    products ||--o{ system_requirements : product_id
    products ||--o{ wishlist_items : product_id
    users ||--o{ wishlist_items : user_id
```

### categories

`id bigint`, `name varchar(100)`, `slug varchar(100)`, `description text?`

- PK: `id`
- UNIQUE: `name`
- UNIQUE: `slug`

### developers

`id bigint`, `name varchar(150)`, `description text?`, `website varchar(2048)?`

- PK: `id`
- UNIQUE: `name`

### product_categories

`product_id bigint`, `category_id bigint`

- PK: `product_id, category_id`

### product_embeddings

`product_id bigint`, `model_version varchar(255)`, `text_hash varchar(64)`, `embedding real[]`, `updated_at timestamp with time zone`

- PK: `product_id`
- CHECK: `array_ndims(embedding) = 1 AND cardinality(embedding) = 384`
- CHECK: `array_position(embedding, NULL::real) IS NULL`

### product_images

`id bigint`, `product_id bigint`, `file_path varchar(64)`, `image_type varchar(16)`, `sort_order integer`, `created_at timestamp with time zone`

- PK: `id`
- UNIQUE: `file_path`
- CHECK: `sort_order >= 0`
- CHECK: `image_type::text = ANY (ARRAY['cover'::character varying, 'screenshot'::character varying]::text[])`
- Индекс `ix_catalog_product_images_product_id (product_id)`

### products

`id bigint`, `owner_user_id integer`, `title varchar(200)`, `slug varchar(150)`, `description text`, `product_type varchar(8)`, `developer_id bigint?`, `publisher_id bigint?`, `price numeric(12, 2)`, `discount_percent smallint`, `release_date date?`, `age_rating smallint?`, `status varchar(14)`, `moderation_reason text?`, `created_at timestamp with time zone`, `updated_at timestamp with time zone`

- PK: `id`
- UNIQUE: `slug`
- CHECK: `age_rating >= 0 AND age_rating <= 18`
- CHECK: `discount_percent >= 0 AND discount_percent <= 100`
- CHECK: `price >= 0::numeric AND price <> 'NaN'::numeric`
- CHECK: `slug::text ~ '^[a-z0-9]+(-[a-z0-9]+)*$'::text`
- CHECK: `status::text = ANY (ARRAY['draft'::character varying, 'pending_review'::character varying, 'rejected'::character varying, 'published'::character varying, 'archived'::character varying]::text[])`
- CHECK: `product_type::text = ANY (ARRAY['game'::character varying, 'software'::character varying]::text[])`
- Индекс `ix_catalog_products_owner_user_id (owner_user_id)`
- Индекс `ix_products_status_id (status, id)`

### publishers

`id bigint`, `name varchar(150)`, `description text?`, `website varchar(2048)?`

- PK: `id`
- UNIQUE: `name`

### reviews

`id bigint`, `user_id integer`, `product_id bigint`, `rating smallint`, `content text`, `is_visible boolean`, `created_at timestamp with time zone`, `updated_at timestamp with time zone`

- PK: `id`
- UNIQUE: `user_id, product_id`
- CHECK: `rating >= 1 AND rating <= 5`
- Индекс `ix_catalog_reviews_product_id (product_id)`

### system_requirements

`id bigint`, `product_id bigint`, `platform varchar(64)`, `requirement_type varchar(16)`, `os varchar?`, `processor varchar?`, `graphics varchar?`, `memory_mb integer?`, `storage_mb integer?`, `additional_notes varchar?`

- PK: `id`
- UNIQUE: `product_id, platform, requirement_type`
- CHECK: `memory_mb > 0 AND storage_mb > 0`
- CHECK: `requirement_type::text = ANY (ARRAY['minimum'::character varying, 'recommended'::character varying]::text[])`

### wishlist_items

`id bigint`, `user_id integer`, `product_id bigint`, `added_at timestamp with time zone`

- PK: `id`
- UNIQUE: `user_id, product_id`

## projects (9)

```mermaid
erDiagram
    users ||--o{ project_audit_logs : actor_user_id
    products ||--o{ project_audit_logs : product_id
    project_invitations ||--o{ project_invitation_roles : invitation_id
    project_roles ||--o{ project_invitation_roles : role_id
    users ||--o{ project_invitations : invited_by
    users ||--o{ project_invitations : invited_user_id
    products ||--o{ project_invitations : product_id
    project_members ||--o{ project_member_permissions : member_id
    project_permissions ||--o{ project_member_permissions : permission_id
    project_members ||--o{ project_member_roles : member_id
    project_roles ||--o{ project_member_roles : role_id
    products ||--o{ project_members : product_id
    users ||--o{ project_members : user_id
    project_permissions
    project_permissions ||--o{ project_role_permissions : permission_id
    project_roles ||--o{ project_role_permissions : role_id
    project_roles
```

### project_audit_logs

`id bigint`, `product_id bigint`, `actor_user_id integer`, `action varchar(64)`, `details jsonb`, `created_at timestamp with time zone`

- PK: `id`
- Индекс `ix_audit_product_id (product_id, id)`

### project_invitation_roles

`invitation_id bigint`, `role_id bigint`

- PK: `invitation_id, role_id`

### project_invitations

`id bigint`, `product_id bigint`, `invited_user_id integer`, `invited_by integer`, `status varchar(16)`, `expires_at timestamp with time zone`, `created_at timestamp with time zone`, `resolved_at timestamp with time zone?`

- PK: `id`
- CHECK: `status::text = ANY (ARRAY['pending'::character varying, 'accepted'::character varying, 'declined'::character varying, 'expired'::character varying, 'revoked'::character varying]::text[])`
- CHECK: `invited_user_id <> invited_by`
- Индекс `ix_projects_project_invitations_invited_user_id (invited_user_id)`
- Индекс UNIQUE `uq_pending_invitation (product_id, invited_user_id) WHERE ((status)::text = 'pending'::text)`

### project_member_permissions

`member_id bigint`, `permission_id bigint`

- PK: `member_id, permission_id`

### project_member_roles

`member_id bigint`, `role_id bigint`

- PK: `member_id, role_id`

### project_members

`id bigint`, `product_id bigint`, `user_id integer`, `joined_at timestamp with time zone`

- PK: `id`
- UNIQUE: `product_id, user_id`
- Индекс `ix_projects_project_members_user_id (user_id)`

### project_permissions

`id bigint`, `code varchar(64)`

- PK: `id`
- UNIQUE: `code`

### project_role_permissions

`role_id bigint`, `permission_id bigint`

- PK: `role_id, permission_id`

### project_roles

`id bigint`, `code varchar(32)`

- PK: `id`
- UNIQUE: `code`
- CHECK: `code::text = ANY (ARRAY['developer'::character varying, 'publisher'::character varying]::text[])`

## commerce (5)

```mermaid
erDiagram
    carts ||--o{ cart_items : cart_id
    products ||--o{ cart_items : product_id
    users ||--o| carts : user_id
    orders ||--o{ order_items : order_id
    products ||--o{ order_items : product_id
    users ||--o{ orders : user_id
    orders ||--o{ payments : order_id
```

### cart_items

`id bigint`, `cart_id bigint`, `product_id bigint`, `added_at timestamp with time zone`

- PK: `id`
- UNIQUE: `cart_id, product_id`

### carts

`id bigint`, `user_id integer`, `created_at timestamp with time zone`, `updated_at timestamp with time zone`

- PK: `id`
- UNIQUE: `user_id`

### order_items

`id bigint`, `order_id bigint`, `product_id bigint`, `product_title varchar(200)`, `original_price numeric(12, 2)`, `discount_percent smallint`, `final_price numeric(12, 2)`

- PK: `id`
- UNIQUE: `order_id, product_id`
- CHECK: `discount_percent >= 0 AND discount_percent <= 100`
- CHECK: `original_price >= 0::numeric AND original_price <> 'NaN'::numeric AND final_price = round(original_price * (100 - discount_percent)::numeric / 100::numeric, 2)`
- Индекс `ix_order_items_product_id (product_id)`

### orders

`id bigint`, `user_id integer`, `status varchar(12)`, `total_amount numeric(12, 2)`, `currency varchar(3)`, `idempotency_key varchar(128)`, `created_at timestamp with time zone`, `updated_at timestamp with time zone`

- PK: `id`
- UNIQUE: `user_id, idempotency_key`
- CHECK: `currency::text = 'RUB'::text`
- CHECK: `status::text = ANY (ARRAY['pending'::character varying, 'paid'::character varying, 'cancelled'::character varying]::text[])`
- CHECK: `total_amount >= 0::numeric AND total_amount <> 'NaN'::numeric`
- Индекс `ix_orders_user_id_id (user_id, id)`

### payments

`id bigint`, `order_id bigint`, `amount numeric(12, 2)`, `payment_method varchar(24)`, `status varchar(12)`, `transaction_id uuid`, `idempotency_key varchar(128)`, `created_at timestamp with time zone`, `completed_at timestamp with time zone?`

- PK: `id`
- UNIQUE: `order_id, idempotency_key`
- UNIQUE: `transaction_id`
- CHECK: `amount >= 0::numeric AND amount <> 'NaN'::numeric`
- CHECK: `(status::text = 'pending'::text) = (completed_at IS NULL)`
- CHECK: `status::text = ANY (ARRAY['pending'::character varying, 'succeeded'::character varying, 'failed'::character varying]::text[])`
- Индекс UNIQUE `uq_successful_payment (order_id) WHERE ((status)::text = 'succeeded'::text)`

## distribution (3)

```mermaid
erDiagram
    product_files ||--o{ download_logs : product_file_id
    users ||--o{ download_logs : user_id
    order_items ||--o| library_items : order_item_id
    products ||--o{ library_items : product_id
    users ||--o{ library_items : user_id
    products ||--o{ product_files : product_id
```

### download_logs

`id bigint`, `user_id integer`, `product_file_id bigint`, `requested_at timestamp with time zone`

- PK: `id`
- Индекс `ix_distribution_download_logs_product_file_id (product_file_id)`
- Индекс `ix_distribution_download_logs_user_id (user_id)`

### library_items

`id bigint`, `user_id integer`, `product_id bigint`, `order_item_id bigint`, `acquired_at timestamp with time zone`

- PK: `id`
- UNIQUE: `order_item_id`
- UNIQUE: `user_id, product_id`

### product_files

`id bigint`, `product_id bigint`, `version varchar(64)`, `platform varchar(64)`, `file_name varchar(160)`, `file_path varchar(32)`, `file_size bigint`, `checksum_sha256 varchar(64)`, `is_active boolean`, `created_at timestamp with time zone`

- PK: `id`
- UNIQUE: `file_path`
- UNIQUE: `product_id, platform, version`
- CHECK: `checksum_sha256::text ~ '^[0-9a-f]{64}$'::text`
- CHECK: `file_size > 0`
