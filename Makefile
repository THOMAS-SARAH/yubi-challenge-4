.PHONY: run test docker-run clean

run:
	pytest -v && python3 -m src.main

test:
	pytest -v

docker-run:
	docker build -t yubi-challenge-4 . && docker run --rm yubi-challenge-4

clean:
	rm -rf .pytest_cache __pycache__ src/__pycache__ tests/__pycache__