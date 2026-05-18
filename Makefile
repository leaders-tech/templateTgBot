# This file gives short root commands for local development, tests, Docker, and agents.
# Edit this file when students or agents need another common repo command.
# Copy an existing target pattern here when adding another simple command.
.DEFAULT_GOAL := help

ifneq (,$(wildcard .env))
include .env
endif

ifneq (,$(wildcard .agent.env))
include .agent.env
endif

DOCKER_COMPOSE := docker compose --env-file .docker.env -f docker-compose.yml -f docker-compose.local.yml
UV_CACHE_DIR ?= /tmp/uv-cache
UV := UV_CACHE_DIR=$(UV_CACHE_DIR) uv
CHECK_ENV = @test -f .env || (echo "Local config file .env was not found. Run make setup first."; exit 1)
CHECK_DOCKER_ENV = @test -f .docker.env || (echo "Docker config file .docker.env was not found. Run make setup first."; exit 1)
CHECK_AGENT_ENV = @test -f .agent.env || (echo "Agent config file .agent.env was not found. Run make setup first."; exit 1)
AGENT_WEB_URL := http://$(AGENT_APP_HOST):$(AGENT_APP_PORT)

.PHONY: help setup bot web test lint format docker stop-docker clean-docker aweb ahealth asql adb-path astop aclean

help:
	@printf "Available commands:\n"
	@printf "  make setup        Install deps and create local env files\n"
	@printf "  make bot          Run the bot with polling for development\n"
	@printf "  make web          Run the webhook web server locally\n"
	@printf "  make test         Run tests\n"
	@printf "  make lint         Run Ruff checks\n"
	@printf "  make format       Format Python code\n"
	@printf "  make docker       Start local Docker stack\n"
	@printf "  make stop-docker  Stop local Docker stack\n"
	@printf "  make clean-docker Stop local Docker stack and delete volumes/images\n"

setup:
	$(UV) sync --all-groups
	test -f .env || cp .env.example .env
	test -f .agent.env || cp .agent.env.example .agent.env
	test -f .docker.env || cp .docker.env.example .docker.env

bot:
	$(CHECK_ENV)
	$(UV) run python -m tgbot.main

web:
	$(CHECK_ENV)
	$(UV) run python -m tgbot.web

test:
	$(UV) run pytest

lint:
	$(UV) run ruff check .

format:
	$(UV) run ruff format .

docker:
	$(CHECK_DOCKER_ENV)
	$(DOCKER_COMPOSE) up -d --build

stop-docker:
	$(CHECK_DOCKER_ENV)
	$(DOCKER_COMPOSE) down --remove-orphans

clean-docker:
	$(CHECK_DOCKER_ENV)
	$(DOCKER_COMPOSE) down -v --remove-orphans --rmi local

aweb:
	$(CHECK_AGENT_ENV)
	mkdir -p .agent
	./scripts/kill_port.sh "$(AGENT_APP_PORT)"
	env APP_MODE=dev APP_HOST="$(AGENT_APP_HOST)" APP_PORT="$(AGENT_APP_PORT)" DB_PATH="$(AGENT_DB_PATH)" PUBLIC_BASE_URL="$(AGENT_WEB_URL)" WEBHOOK_SECRET="$(AGENT_WEBHOOK_SECRET)" SKIP_TELEGRAM_WEBHOOK_SETUP=1 BOT_TOKEN="$(AGENT_BOT_TOKEN)" $(UV) run python -m tgbot.web

ahealth:
	$(CHECK_AGENT_ENV)
	curl -fsS "$(AGENT_WEB_URL)/health"

asql:
	$(CHECK_AGENT_ENV)
	@test -n "$(SQL)" || (echo "Missing SQL='select ...' for make asql."; exit 1)
	env DB_PATH="$(AGENT_DB_PATH)" $(UV) run python ./scripts/agent_sql.py "$(SQL)"

adb-path:
	$(CHECK_AGENT_ENV)
	python3 -c 'from pathlib import Path; print(Path("$(AGENT_DB_PATH)").resolve())'

astop:
	$(CHECK_AGENT_ENV)
	./scripts/kill_port.sh "$(AGENT_APP_PORT)"

aclean:
	$(CHECK_AGENT_ENV)
	$(MAKE) --no-print-directory astop
	rm -rf .agent
