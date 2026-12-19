# Демонстрационный запуск через Docker Compose

Нужны Docker с Linux-контейнерами и Compose v2. Команды рассчитаны на PowerShell из корня проекта. При первом запуске нужен интернет для образов, CPU-версии PyTorch и многоязычной модели. Приложение и PostgreSQL доступны только на локальном компьютере.

## Отдельное окружение

Создайте файл `.env` по образцу `.env.example`, если его ещё нет. Укажите непустые POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD и случайный JWT_SECRET длиной от 32 символов. Храните секреты вне Git. Используйте отдельные значения для демонстрации. Переменные текущей оболочки имеют приоритет над файлом. Чтобы убрать старые значения, откройте отдельное окно PowerShell и выполните команды ниже. Имя проекта и порты отделяют демонстрацию от обычного запуска через setup.cmd.

```powershell
Remove-Item Env:POSTGRES_DB,Env:POSTGRES_USER,Env:POSTGRES_PASSWORD,Env:JWT_SECRET,Env:ENVIRONMENT -ErrorAction SilentlyContinue
$env:COMPOSE_PROJECT_NAME = "game-store-demo"
$env:DB_PORT = "55432"
$env:APP_PORT = "18000"
docker compose config -q
docker compose build app
docker compose up -d --wait db
docker compose run --rm app alembic upgrade head
docker compose run --rm app python -m scripts.download_embedding_model
docker compose run --rm app python -m scripts.seed
docker compose run --rm app python -m scripts.refresh_embeddings
docker compose up -d --wait app
```

В новом окне снова задайте те же COMPOSE_PROJECT_NAME, DB_PORT и APP_PORT. Без них Compose работает с обычным проектом и портами 5432 и 8000. В контейнере драйвер получает адрес db и параметры подключения через переменные PGHOST, PGDATABASE, PGUSER и PGPASSWORD. Локальный DATABASE_URL в .env менять не нужно.

Скрипты создания схем PostgreSQL выполняются только для нового тома. При обновлении сначала сделайте резервную копию, остановите app, пересоберите образ, примените миграции отдельной командой и запустите app. При смене модели повторите её загрузку и пересчёт векторов. Сервис читает модель из тома embedding_cache. Проверка готовности /ready проверяет соединение с базой. Для проверки модели выполните поиск по смыслу.

## Демонстрационные данные

При первом запуске seed запросит пароль длиной от 8 до 128 символов для обоих учебных аккаунтов. Для автоматического запуска передайте переменную окружения DEMO_PASSWORD через `docker compose run --rm -e DEMO_PASSWORD app python -m scripts.seed`. Скрипт запрещён в production. Если в базе есть пользователи или товары, он завершится без изменений. Повторный запуск не сбрасывает пароли.

- **demo_owner** владеет четырьмя играми и двумя программами. В разделе проектов можно открыть карточки и проверить управление доступом.
- **demo_buyer** приобрёл River Town и Light Lab, оставил два отзыва и добавил Island Architect и Pixel Desk в избранное. Откройте библиотеку и скачайте ZIP с текстовым файлом README.txt. Для проверки оформления заказа купите Island Architect со скидкой. Платёж учебный.

Для отдельного администратора выполните `docker compose run --rm app python -m scripts.create_admin` после seed. Импорт локального каталога Steam не требуется. Все шесть продуктов получают обложки, закрытые ZIP-архивы и векторы. При последующем пересчёте неизменённые карточки пропускаются.

- [Магазин](http://127.0.0.1:18000/ui/)
- [Swagger UI](http://127.0.0.1:18000/docs)
- [Готовность БД](http://127.0.0.1:18000/ready)

## Остановка и резервное копирование

Команда `docker compose down` удаляет контейнеры, сохраняя тома postgres_data, private_storage и embedding_cache. Для повторного запуска используйте `docker compose up -d --wait`. Флаг --volumes удаляет и данные. Тома отдельного проекта не содержат локальных файлов из .local/storage.

Для согласованной копии остановите запись в БД, включая другие клиенты. Оставьте db запущенной. Команды сохраняют дамп PostgreSQL и закрытые файлы в отдельной папке. Проверьте успешное завершение каждой команды и храните копию в защищённом месте. Модель можно скачать повторно.

```powershell
docker compose stop app
$backup = (New-Item -ItemType Directory -Path (".local/backup-" + (Get-Date -Format yyyyMMdd-HHmmss)) -Force).FullName
docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc -f /tmp/store.dump'
docker compose cp db:/tmp/store.dump "$backup/store.dump"
docker compose exec -T db rm /tmp/store.dump
docker compose run --rm --no-deps -v "${backup}:/backup" app python -m tarfile -c /backup/storage.tar /storage
docker compose up -d --wait app
```

Для восстановления используйте новый проект с пустыми томами и теми же параметрами доступа. Запустите db, скопируйте дамп в контейнер и восстановите его через pg_restore. Схемы уже созданы при инициализации PostgreSQL, поэтому при восстановлении полного дампа используйте --clean --if-exists только в этой новой базе. Распакуйте каталог storage из доверенной копии в том private_storage, сохранив относительные пути builds и images. Затем выполните миграции, загрузку модели и запуск приложения.

## Автоматическая проверка

Запустите `python scripts/check_deployment.py` из корня репозитория. Нужны Docker и Python 3.10+ без библиотек проекта. Скрипт создаёт временный проект со случайным именем, портами и паролями. Он использует локальный кеш .local/models при наличии модели, иначе скачивает её. После двух запусков seed скрипт пересоздаёт контейнеры и проверяет интерфейс, поиск, отзывы, избранное, библиотеку и ZIP. В конце он удаляет только временный проект и его тома.
