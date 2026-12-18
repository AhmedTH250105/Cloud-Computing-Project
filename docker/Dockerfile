FROM python:3.13-slim

WORKDIR /app

COPY benchmarks/ ./benchmarks/
COPY data/input/ ./data/input/

CMD ["python", "benchmarks/hello_world.py"]