# Payout Service

Микросервис для обработки выплат с использованием **Django**, **Celery**
и **Redis**.

## Функциональность

-   CRUD-операции по выплатам
-   Асинхронная обработка через Celery
-   Автоматическое обновление статусов
-   REST API + OpenAPI документация
-   Админ-панель Django
-   Health Check эндпоинты

# API Эндпоинты

## Payouts

### **GET /api/payouts/**

Получение списка заявок.

### **GET /api/payouts/{id}/**

Получение заявки по ID.

### **POST /api/payouts/**

Создание новой заявки.

### **PATCH /api/payouts/{id}/**

Частичное обновление заявки (в первую очередь --- статуса).

### **DELETE /api/payouts/{id}/**

Удаление заявки.

## Технологический стек

-   **Backend:** Django 4.2, DRF
-   **Async:** Celery, Redis
-   **Database:** PostgreSQL
-   **Broker/Cache:** Redis
-   **Docs:** drf-spectacular
-   **Containers:** Docker, Docker Compose

## Быстрый старт

### Предварительные требования

-   Docker 20.10+
-   Docker Compose 2.0+
-   Python 3.11+

### Установка и запуск

``` bash
git clone https://github.com/mrMaks2/test_task_UKSK.git
cp .env.example .env
make build
make up
make migrate
```

### Доступ к сервисам

-   http://localhost:8000
-   http://localhost:8000/api/swagger/
-   http://localhost:8000/api/redoc/
-   http://localhost:8000/admin/

## Make команды

``` bash
make up           # Запуск всех сервисов
make down         # Остановка всех сервисов
make logs         # Просмотр логов
make test         # Запуск тестов
make migrate      # Применение миграций
make worker       # Запуск Celery worker
make beat         # Запуск Celery beat
make shell        # Django shell
make clean        # Очистка (контейнеры, volumes)
```

## Тестирование

``` bash
make test               # Все тесты
make test-coverage      # Тесты с покрытием
make lint               # Линтинг кода
make format             # Форматирование кода
```

# Деплой в продакшн

## Архитектура продакшн окружения

Для промышленного развертывания рекомендуется:

-   **Контейнеризация:** Все сервисы в Docker контейнерах\
-   **Оркестрация:** Kubernetes или Docker Swarm\
-   **Балансировка:** Nginx/Traefik как reverse proxy\
-   **База данных:** Управляемый PostgreSQL (RDS, Cloud SQL)\
-   **Кэш:** Управляемый Redis (ElastiCache, Memorystore)\
-   **Мониторинг:** Prometheus + Grafana\
-   **Логи:** ELK Stack или Loki\
-   **CI/CD:** GitLab CI/CD или GitHub Actions

## Необходимые сервисы

-   Django + Gunicorn (3+ воркера)\
-   PostgreSQL с репликацией\
-   Redis кластер\
-   Celery Workers (2+)\
-   Celery Beat\
-   Nginx как reverse proxy

## Шаги деплоя

### Подготовка инфраструктуры:

-   Виртуальные машины / контейнеры\
-   Сеть и безопасность\
-   Дисковое пространство

### Настройка окружения:

``` bash
DEBUG=False
SECRET_KEY=<secure-random-key>
ALLOWED_HOSTS=your-domain.com
DATABASE_URL=postgresql://...
REDIS_URL=redis://...
```

### Развертывание:

``` bash
docker-compose -f docker-compose.prod.yml up -d
docker-compose -f docker-compose.prod.yml exec web python manage.py migrate
docker-compose -f docker-compose.prod.yml exec web python manage.py collectstatic
docker-compose -f docker-compose.prod.yml exec web python manage.py createsuperuser
```

## Мониторинг и логирование

-   Настройка health checks\
-   Мониторинг метрик\
-   Централизованное логирование

## Рекомендации для продакшн

### Безопасность:

-   HTTPS (Let's Encrypt)\
-   Firewall\
-   Регулярные обновления\
-   Бэкапы БД

### Масштабирование:

-   Горизонтальное масштабирование воркеров\
-   Кэширование\
-   Балансировка нагрузки

### Наблюдаемость:

-   Метрики Celery\
-   Логи приложения\
-   Мониторинг БД