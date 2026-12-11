# Floorwalker for a Linux server without a GPU. The build context is the repo root, since
# the image needs sai1/ and the frozen pack (../.dockerignore limits what it can read):
#   docker compose build                                (in sai1/)
#   docker build -f sai1/Dockerfile -t floorwalker .    (in the repository root)
# Base image and uv are pinned by tag and digest; update both together.
ARG PYTHON_IMAGE=python:3.12.16-slim-trixie@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b

FROM ${PYTHON_IMAGE} AS venv
COPY --from=ghcr.io/astral-sh/uv:0.11.24@sha256:99ea34acedc870ba4ad11a1f540a1c04267c9f30aadc465a94406f52dfda2c36 /uv /usr/local/bin/uv
COPY sai1/requirements-cpu.txt /tmp/requirements-cpu.txt
# Same versions as requirements.txt, but torch is the CPU build (--torch-backend cpu
# points uv at PyTorch's index) and there are no CUDA libraries.
RUN uv venv /opt/venv --python /usr/local/bin/python3.12 \
 && uv pip sync --python /opt/venv/bin/python --torch-backend cpu \
        --no-cache --compile-bytecode /tmp/requirements-cpu.txt

FROM ${PYTHON_IMAGE}
# Models are downloaded into the "models" volume: the reranker via HF_HOME, bge-m3 via
# LLAMA_INDEX_CACHE_DIR (by default in the home folder, lost with the container).
# DISABLE_SAFETENSORS_CONVERSION: bge-m3 loads pytorch_model.bin from its pinned commit;
# without this, transformers also fetches a converted model.safetensors (2.3 GB) from an
# open PR on the model repo, which is never used.
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HF_HOME=/models/huggingface \
    LLAMA_INDEX_CACHE_DIR=/models/llama_index \
    DISABLE_SAFETENSORS_CONVERSION=1

# Non-root. data/ and /models are volumes in compose.yaml and pick up this ownership
# when first created.
RUN groupadd --gid 10001 app \
 && useradd --uid 10001 --gid app --create-home --shell /usr/sbin/nologin app \
 && mkdir -p /app/sai1/data /models \
 && chown app:app /app/sai1/data /models

COPY --from=venv /opt/venv /opt/venv

# Same relative location as in the repo, where rag/config.py expects it. The build fails
# if a file differs from the pack's freeze record.
COPY Hypercare_Pack_B_v2.0/ /app/Hypercare_Pack_B_v2.0/
RUN cd /app/Hypercare_Pack_B_v2.0 && python tools/verify_freeze.py

COPY sai1/app.py /app/sai1/app.py
COPY sai1/prompts/ /app/sai1/prompts/
COPY sai1/rag/ /app/sai1/rag/
# the built page only; it is committed, so the image needs no Node.js
COPY sai1/frontend/dist/ /app/sai1/frontend/dist/

WORKDIR /app/sai1
USER app
EXPOSE 7860
# HF_HUB_OFFLINE: load the models from the volume without contacting huggingface.co,
# otherwise the first question waits over a minute when it's unreachable. Other commands
# (e.g. the index build) replace this CMD and may download.
# All interfaces; compose.yaml publishes the port on 127.0.0.1 only.
CMD ["env", "HF_HUB_OFFLINE=1", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860"]
