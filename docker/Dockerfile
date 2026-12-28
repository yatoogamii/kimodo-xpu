FROM docker.io/library/ubuntu:26.04 AS runtime
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    ca-certificates libze1 libze-intel-gpu1 libgomp1 libgl1 libglib2.0-0t64 \
    && rm -rf /var/lib/apt/lists/*
ENV PATH="/opt/venv/bin:$PATH" PYTHONPATH=/opt/kimodo \
    PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

FROM runtime AS build
COPY --from=ghcr.io/astral-sh/uv:0.9.30 /uv /usr/local/bin/uv
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    git build-essential libeigen3-dev && rm -rf /var/lib/apt/lists/*
ENV UV_PYTHON_INSTALL_DIR=/opt/python UV_NO_CACHE=1 VIRTUAL_ENV=/opt/venv
RUN uv venv --python 3.11 /opt/venv && \
    uv pip install --index-url https://download.pytorch.org/whl/xpu \
    'torch==2.11.0+xpu' 'torchvision==0.26.0+xpu' 'torchaudio==2.11.0+xpu'
RUN uv pip install cmake==3.31.10 pybind11==3.1.0
WORKDIR /opt/kimodo
RUN git init -q && git fetch --depth 1 https://github.com/nv-tlabs/kimodo.git \
    e1c219c99b4b94ba48be1fb6a1cbc64ecee4c954 && git checkout -q --detach FETCH_HEAD
COPY patches/ /tmp/patches/
RUN git apply /tmp/patches/*.patch && rm -rf .git && \
    pybind11_DIR="$(python -m pybind11 --cmakedir)" uv pip install -e . \
    'torch==2.11.0+xpu' 'peft==0.22.0' 'huggingface-hub==1.33.0' \
    'viser @ git+https://github.com/nv-tlabs/kimodo-viser.git@7c82ad8f8640bad9dff8ded5c5eee908eeb08f11' \
    'py-soma-x @ git+https://github.com/NVlabs/SOMA-X.git@01ab5b5c0876058bd27d34b1607d74b2e55e0cf4' \
    && uv pip check

FROM docker.io/library/node:22-bookworm-slim AS frontend
WORKDIR /client
COPY --from=build /opt/venv/lib/python3.11/site-packages/viser/client/ ./
RUN npm ci --legacy-peer-deps --no-audit --no-fund && \
    ./node_modules/.bin/vite build --base ./ --outDir build

FROM runtime
# Ubuntu's 26.05 compute runtime aborted during B580 initialization.
# Use Intel's matched 26.44 user-space packages, verified before installation.
WORKDIR /tmp/neo
RUN apt-get update && apt-get install -y --no-install-recommends curl && \
    igc=https://github.com/intel/intel-graphics-compiler/releases/download/v2.43.9 && \
    neo=https://github.com/intel/compute-runtime/releases/download/26.44.40734.8 && \
    curl --fail --location --retry 3 -o core.deb "$igc/intel-igc-core-2_2.43.9+23453_amd64.deb" && \
    curl --fail --location --retry 3 -o compiler.deb "$igc/intel-igc-opencl-2_2.43.9+23453_amd64.deb" && \
    curl --fail --location --retry 3 -o gmm.deb "$neo/libigdgmm12_22.10.2_amd64.deb" && \
    curl --fail --location --retry 3 -o ze.deb "$neo/libze-intel-gpu1_26.44.40734.8-0_amd64.deb" && \
    printf '%s\n' \
    '552916f771d8ec69a04e88f7c5a760f29c9cb2302dbf721ebde2144eae94817f  core.deb' \
    'aec09bf2e1f30f6bfb79597a42b3f7d9935c5835c5cfbf863f28ceff48fc88d6  compiler.deb' \
    '053fceadb84a1d2f9a30a0d1bc9b16424b3f1a90cc49900fcd80aadcf25c8a4d  gmm.deb' \
    '9e0a335ffeee6d38974b275d074ef2a95c48ddddbd507af810418857278e8142  ze.deb' | sha256sum -c - && \
    apt-get install -y --no-install-recommends ./*.deb && rm -rf ./*.deb /var/lib/apt/lists/*
WORKDIR /opt/kimodo
COPY --from=build /opt/ /opt/
COPY --from=frontend /client/build/ /opt/venv/lib/python3.11/site-packages/viser/client/build/
COPY preflight.py LICENSE NOTICE /opt/kimodo-xpu/
ENV HOME=/home/ubuntu HF_HOME=/home/ubuntu/huggingface \
    SERVER_NAME=0.0.0.0 SERVER_PORT=7860 KIMODO_DEVICE=xpu:0 \
    TEXT_ENCODER_MODE=local TEXT_ENCODER_DEVICE=cpu \
    HF_HUB_DISABLE_XET=1 OMP_NUM_THREADS=6 MALLOC_ARENA_MAX=2 MALLOC_TRIM_THRESHOLD_=131072
# Use Viser's prebuilt-only path even when cached frontend layers have older timestamps.
RUN rm -rf /opt/venv/lib/python3.11/site-packages/viser/client/src && \
    install -d -o ubuntu -g ubuntu "$HF_HOME" && \
    mkdir -p kimodo/assets/demo/examples && chown -R ubuntu:ubuntu kimodo/assets/demo/examples
USER ubuntu
RUN HF_HUB_OFFLINE=1 python -c 'import torch, motion_correction._motion_correction, kimodo.demo.app; assert torch.version.xpu'
EXPOSE 7860
CMD ["kimodo_demo", "--model", "Kimodo-SOMA-RP-v1.2"]
