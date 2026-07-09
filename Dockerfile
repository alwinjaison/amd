FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgomp1 \
    && pip install --no-cache-dir -r requirements.txt llama-cpp-python \
    && apt-get purge -y --auto-remove build-essential \
    && rm -rf /var/lib/apt/lists/*

# The judged image is remote/deterministic-first. The optional llama.cpp local
# path remains in src/local.py for experiments, but model weights are not baked
# into the submission image by default.
COPY src/ src/

# Contract: reads /input/tasks.json, writes /output/results.json, exits 0.
# All config (FIREWORKS_API_KEY, FIREWORKS_BASE_URL, ALLOWED_MODELS) is
# injected by the judging harness at runtime; nothing is baked in.
CMD ["python", "-m", "src.main"]
