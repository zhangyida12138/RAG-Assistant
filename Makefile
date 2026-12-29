.PHONY: up pull test

# Let other registries finish even if one disconnects. The second pass
# retries only missing images and propagates any remaining error.
PULL_MISSING = docker compose pull --policy missing --include-deps

up:
	$(PULL_MISSING) --ignore-pull-failures $(SERVICES)
	docker compose up -d --pull missing $(SERVICES)

pull:
	$(PULL_MISSING) --ignore-pull-failures $(SERVICES)
	$(PULL_MISSING) $(SERVICES)

test:
	uv run python -m unittest discover -s tests -v
