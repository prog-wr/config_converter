install:
	python -m pip install -r requirements.txt

run:
	python src/converter.py < examples/server.conf

test:
	python -m unittest discover -s tests
