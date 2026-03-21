# Skill Test Framework
# Usage:
#   make test              Run lint + unit (fast, ~1s)
#   make lint              L1: Structure validation
#   make unit              L2: Trigger eval dry-run (validates eval sets)
#   make integration S=X   L3: Session tests (2-3 min per scenario)
#   make benchmark S=X     L4: Skill value comparison
#   make report            Show test coverage inventory
#   make test-skill S=X    All layers for one skill
#
# Set ROOT to the plugin directory you're testing (default: cwd)
#   make test ROOT=/path/to/my-plugin

SCRIPTS := skills/test-framework/scripts
ROOT ?= .
DEBUG_FLAG := $(if $(DEBUG),--debug,)

.PHONY: test lint unit integration benchmark report test-skill help

help: ## Show this help
	@echo "Skill Test Framework"
	@echo ""
	@echo "  make test              Lint + unit (fast, run after every change)"
	@echo "  make lint              L1: Structure validation across all skills"
	@echo "  make unit              L2: Validate trigger eval sets exist and are balanced"
	@echo "  make integration       L3: Multi-turn session tests"
	@echo "  make integration S=X   L3: Session test for one skill only"
	@echo "  make benchmark S=X     L4: Skill value comparison (with vs without)"
	@echo "  make report            Show test coverage inventory"
	@echo "  make test-skill S=X    All layers for one skill"
	@echo ""
	@echo "Options:"
	@echo "  ROOT=/path/to/plugin   Plugin directory to test (default: cwd)"
	@echo "  S=skill-name           Target skill for test-skill/integration/benchmark"
	@echo "  DEBUG=1                Show response captures in L3 integration tests"
	@echo ""
	@echo "Examples:"
	@echo "  make lint ROOT=../../plugins/sdlc        Validate sdlc plugin structure"
	@echo "  make integration S=my-skill              Test my-skill session scenarios"
	@echo "  make benchmark S=my-skill                Compare my-skill with vs without"

## Fast tests (run after every change)
test: lint unit

## L1: Structure validation
lint:
	@uv run $(SCRIPTS)/validate.py --root $(ROOT)

## L2: Trigger eval dry-run (validates eval set structure)
unit:
	@echo ""
	@echo "=== Trigger Eval Coverage ==="
	@for evalfile in $$(ls $(ROOT)/tests/evals/triggers/*.json 2>/dev/null); do \
		skill=$$(basename $$evalfile .json); \
		printf "  %-20s " "$$skill"; \
		uv run $(SCRIPTS)/run_trigger_eval.py \
			--eval-set $$evalfile \
			--skill-path skills/$$skill \
			--root $(ROOT) \
			--dry-run 2>&1 | grep -o '[0-9]* positive.*' || echo "error"; \
	done
	@echo ""

## L3: Integration tests
integration:
ifdef S
	@uv run $(SCRIPTS)/session_test.py \
		--scenario $$(ls $(ROOT)/tests/evals/scenarios/*$(S)*.json 2>/dev/null | head -1) \
		--root $(ROOT) --verbose $(DEBUG_FLAG)
else
	@echo "=== Integration Tests (L3) ==="
	@for scenario in $(ROOT)/tests/evals/scenarios/*.json; do \
		name=$$(basename $$scenario .json); \
		echo ""; \
		echo "--- $$name ---"; \
		uv run $(SCRIPTS)/session_test.py \
			--scenario $$scenario \
			--root $(ROOT) --verbose $(DEBUG_FLAG) 2>&1 | tail -15; \
	done
endif

## L4: Skill value comparison
benchmark:
ifndef S
	@echo "Usage: make benchmark S=skill-name"
	@echo "Example: make benchmark S=my-skill"
	@exit 1
endif
	@uv run $(SCRIPTS)/compare_skill.py \
		--skill $(S) \
		--scenario $$(ls $(ROOT)/tests/evals/scenarios/*$(S)*.json 2>/dev/null | head -1) \
		--root $(ROOT) --verbose \
		--save-to $(ROOT)/tests/benchmarks/

## All layers for one skill
test-skill:
ifndef S
	@echo "Usage: make test-skill S=skill-name"
	@echo "Example: make test-skill S=my-skill"
	@exit 1
endif
	@uv run $(SCRIPTS)/test_skill.py $(S) --root $(ROOT)

## Show test coverage inventory
report:
	@uv run $(SCRIPTS)/test_skill.py --inventory --root $(ROOT)
