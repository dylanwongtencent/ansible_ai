.PHONY: install install-all test api demo package-collection

install:
	pip install -e .

install-all:
	pip install -e .[all]

test:
	pytest -q

api:
	ansible-ai-fabric api --host 0.0.0.0 --port 8000

demo:
	ansible-ai-fabric workflow run examples/workflows/hello_echo.yml --input goal="ship agentic ansible ops" --input output_path="outputs/hello.md"

package-collection:
	cd collection/ansible_collections/opsmate/ai && ansible-galaxy collection build
