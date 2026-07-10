FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgomp1 \
    && pip install --no-cache-dir -r requirements.txt llama-cpp-python \
    && apt-get purge -y --auto-remove build-essential \
    && rm -rf /var/lib/apt/lists/*

# Bake the local model weights into the image so the local SLM path is always
# available in the offline grading container.
COPY src/ src/
COPY models/ /models/

# Contract: reads /input/tasks.json, writes /output/results.json, exits 0.
# All config (FIREWORKS_API_KEY, FIREWORKS_BASE_URL, ALLOWED_MODELS) is
# injected by the judging harness at runtime; nothing is baked in.
CMD ["python", "-m", "src.main"]
