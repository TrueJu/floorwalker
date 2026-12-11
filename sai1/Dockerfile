# Floorwalker for a Linux server without a GPU. The build context is the repo root, since
# the image needs sai1/ and the frozen pack (../.dockerignore limits what it can read):
#   docker compose build                                (in sai1/)
#   docker build -f sai1/Dockerfile -t floorwalker .    (in the repository root)
# The image holds bge-m3 and the search index, so a server only needs a .env to run it.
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
# bge-m3 goes to LLAMA_INDEX_CACHE_DIR (by default in the home folder).
# DISABLE_SAFETENSORS_CONVERSION: bge-m3 loads pytorch_model.bin from its pinned commit;
# without this, transformers also fetches a converted model.safetensors (2.3 GB) from an
# open PR on the model repo, which is never used.
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HF_HOME=/models/huggingface \
    LLAMA_INDEX_CACHE_DIR=/models/llama_index \
    DISABLE_SAFETENSORS_CONVERSION=1

# wget for the health check in the server's compose file. Non-root user; /models and
# /app/index are written by the build steps below, data/ by the app (a volume in
# compose.yaml, which picks up this ownership when first created).
RUN apt-get update \
 && apt-get install -y --no-install-recommends wget \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd --gid 10001 app \
 && useradd --uid 10001 --gid app --create-home --shell /usr/sbin/nologin app \
 && mkdir -p /app/sai1/data /app/index /models \
 && chown app:app /app/sai1/data /app/index /models

COPY --from=venv /opt/venv /opt/venv

# The model in a layer of its own, below the code: an update of the code or the pack
# leaves these 2.3 GB as they are. Same name and commit as rag/config.py (a test checks).
ARG EMBED_MODEL=BAAI/bge-m3
ARG EMBED_MODEL_REVISION=5617a9f61b028005a4858fdac845db406aefb181
USER app
RUN python -c "import sys; \
from llama_index.embeddings.huggingface import HuggingFaceEmbedding; \
HuggingFaceEmbedding(model_name=sys.argv[1], revision=sys.argv[2], device='cpu')" \
    "$EMBED_MODEL" "$EMBED_MODEL_REVISION"
USER root

# From here on nothing is downloaded. No reranker in the image (SPEC 9.1), and the index
# lives outside data/, so a volume on data/ never hides it.
ENV HF_HUB_OFFLINE=1 \
    RAG_RERANK=0 \
    RAG_CHROMA_PATH=/app/index/chroma_db \
    RAG_WARM_UP=1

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
# offline, so this fails if the model layer misses a file
RUN python -m rag.build_index

EXPOSE 3000
# All interfaces, IPv4; compose.yaml and the server publish the port on 127.0.0.1 only.
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "3000"]
