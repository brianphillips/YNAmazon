COMPOSE := docker compose
PRIMARY_SERVICE := ynamazon
SARAH_SERVICE := ynamazon_sarah
SARAH_PROFILE := sarah

.PHONY: build dry-run sync print-amazon print-amazon-primary print-amazon-sarah print-ynab

build:
	$(COMPOSE) build $(PRIMARY_SERVICE) $(SARAH_SERVICE)

dry-run:
	$(COMPOSE) run --rm $(PRIMARY_SERVICE) yna ynamazon --dry-run
	$(COMPOSE) --profile $(SARAH_PROFILE) run --rm $(SARAH_SERVICE) yna ynamazon --dry-run

sync:
	$(COMPOSE) run --rm $(PRIMARY_SERVICE) yna ynamazon
	$(COMPOSE) --profile $(SARAH_PROFILE) run --rm $(SARAH_SERVICE) yna ynamazon

print-amazon: print-amazon-primary print-amazon-sarah

print-amazon-primary:
	$(COMPOSE) run --rm $(PRIMARY_SERVICE) yna print-amazon

print-amazon-sarah:
	$(COMPOSE) --profile $(SARAH_PROFILE) run --rm $(SARAH_SERVICE) yna print-amazon

print-ynab:
	$(COMPOSE) run --rm $(PRIMARY_SERVICE) yna print-ynab
