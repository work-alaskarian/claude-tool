.PHONY: help install install-dev test lint format clean build deploy

help:
	@echo "SSH MCP Server - Available commands:"
	@echo "  make install      - Install dependencies"
	@echo "  make install-dev  - Install development dependencies"
	@echo "  make test         - Run tests"
	@echo "  make lint         - Run linting"
	@echo "  make format       - Format code with black"
	@echo "  make clean        - Clean build artifacts"
	@echo "  make build        - Build package"
	@echo "  make deploy       - Deploy to PyPI"

install:
	pip install -r ssh-remote-tool/requirements.txt

install-dev:
	pip install -r ssh-remote-tool/requirements.txt
	pip install black flake8 mypy pytest pytest-cov pre-commit
	pre-commit install

test:
	python ssh-remote-tool/test_mcp_server.py

lint:
	flake8 ssh-remote-tool/ --max-line-length=100 --ignore=E203,W503,E402
	mypy ssh-remote-tool/ --ignore-missing-imports --no-strict-optional

format:
	black ssh-remote-tool/

clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf .pytest_cache/
	rm -rf .mypy_cache/
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name '*.pyc' -delete

build:
	python -m build
	twine check dist/*

deploy: clean build
	twine upload dist/*

docker-build:
	docker build -t ssh-mcp-server:latest .

docker-run:
	docker run -it --rm \
		-v ~/.ssh-remote:/root/.ssh-remote \
		ssh-mcp-server:latest
