.PHONY: check lint test

check: lint test

lint:
	bash -n bin/ai-fallback
	@if [ -f install.sh ]; then bash -n install.sh; fi
	@if command -v shellcheck >/dev/null; then shellcheck -S warning bin/ai-fallback install.sh; else echo "shellcheck not installed: skipped"; fi

test:
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
