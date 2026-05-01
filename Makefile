.PHONY: up down logs shell build \
        migrate makemigrations showmigrations sqlmigrate dbshell \
        test test-v test-k

# ── Development ────────────────────────────────────────────────────────────────

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f

shell:
	docker compose run --rm web bash

build:
	docker compose build

# ── Database ───────────────────────────────────────────────────────────────────

migrate:
	docker compose run --rm web python manage.py migrate

makemigrations:
	docker compose run --rm web python manage.py makemigrations

showmigrations:
	docker compose run --rm web python manage.py showmigrations

# Usage: make sqlmigrate APP=orders MIGRATION=0002
sqlmigrate:
	docker compose run --rm web python manage.py sqlmigrate $(APP) $(MIGRATION)

dbshell:
	docker compose run --rm web python manage.py dbshell

# ── Testing ────────────────────────────────────────────────────────────────────

test:
	docker compose --profile test run --rm test pytest

test-v:
	docker compose --profile test run --rm test pytest -v

# Usage: make test-k K=TestGetOrder
test-k:
	docker compose --profile test run --rm test pytest -v -k "$(K)"