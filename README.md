# Kimodo-XPU

Run [NVIDIA Kimodo](https://github.com/nv-tlabs/kimodo) on an Intel GPU using
PyTorch XPU. Generate motion from text, edit it in NVIDIA's browser interface,
and export the result. 

<p align="center">
  <img src="./assets/demo.gif"
       alt="Kimodo-XPU generating a human animation on Intel Arc B580"
       width="900">
</p>

<p align="center">
  <em>Motion generation on Intel Arc B580 12 GB using
  PyTorch XPU and CPU text encoding.</em>
</p>

This is an unofficial community patch set, independent of NVIDIA and Intel.

## Choose a setup · v0.1.0-alpha

- **[Manual](#before-you-start):** manage your own Python packages and apply
  the patches to a local checkout.
- **[Docker Compose](docker/README.md):** build a local Linux image for the web
  interface, then start and stop it with Compose. The container supplies its
  own Python and Intel user-space libraries. No host driver installer is included.

Both routes require a working host GPU driver and your own model access.

## What changed

| Patch | Purpose |
| --- | --- |
| [01-intel-xpu](patches/01-intel-xpu.patch) | Shares device selection between the CLI and demo, supports `KIMODO_DEVICE`, and skips the CUDA health check on other devices. |
| [02-llm2vec](patches/02-llm2vec.patch) | Loads the standard Llama 3 MNTP backbone and its adapter explicitly via PEFT to avoid mismatched LoRA keys. Independent of XPU. |
| [03-demo-ready](patches/03-demo-ready.patch) | Keeps Generate disabled while the browser session initializes its first character. |

When `KIMODO_DEVICE` is unset, the patched code tries CUDA, XPU, then CPU.
Set `KIMODO_DEVICE=xpu:0` to request Intel explicitly and fail if XPU is
unavailable. CPU text encoding is an existing Kimodo feature.

## Before you start

- A GPU supported by [PyTorch XPU](https://docs.pytorch.org/docs/stable/notes/get_start_xpu.html),
  a working Intel GPU driver, Level Zero loader and Intel compute runtime.
  On Linux, your account needs access to the GPU render device.
- Git, an isolated Python environment, and an **XPU build** of PyTorch.
  Use the PyTorch guide above to choose packages for your platform.
- For Kimodo's native motion correction extension: a C++17 compiler, CMake,
  Python development headers, and a build tool such as Make or Ninja.
  Upstream CMake can fetch Eigen and pybind11 if absent.
- For the demo: NVIDIA's Kimodo fork of Viser and SOMA-X via the upstream
  `all` extra. Viser may download Node.js and build the web client on first launch.
- For generation: access to the gated [Meta Llama 3 8B Instruct](https://huggingface.co/meta-llama/Meta-Llama-3-8B-Instruct)
  model and space for the checkpoints. CPU offloading trades VRAM for system RAM.
  See [tested configuration and limitations](TESTED.md) before choosing hardware.

## Manual setup

Run the examples from the root of this repository in a Bash-compatible shell.
Activate your preferred Python environment first. The Git revision below identifies
the **source** the patches were tested against; it doesn't select package versions.

### 1. Get the upstream source and review the patches

```bash
git clone https://github.com/nv-tlabs/kimodo.git upstream
git -C upstream checkout --detach e1c219c99b4b94ba48be1fb6a1cbc64ecee4c954
git -C upstream apply --check ../patches/01-intel-xpu.patch ../patches/02-llm2vec.patch ../patches/03-demo-ready.patch
git -C upstream apply ../patches/01-intel-xpu.patch ../patches/02-llm2vec.patch ../patches/03-demo-ready.patch
git -C upstream diff
```

For device support alone, use only `01-intel-xpu.patch` in both commands.
If the check fails, verify the revision and look for existing edits before applying.

### 2. Prepare your environment

After selecting your XPU PyTorch build, follow the
[upstream environment guide](https://github.com/nv-tlabs/kimodo/blob/e1c219c99b4b94ba48be1fb6a1cbc64ecee4c954/docs/source/getting_started/installation_virtual_env.md)
using the **patched local checkout**. Choose the CLI or demo configuration.
For example, if you use pip, the editable demo installation is
`python -m pip install -e 'upstream[all]'`; for CLI only, use
`python -m pip install -e upstream` instead. Review
`upstream/pyproject.toml` first: Kimodo declares its own dependencies and
version constraints. This repository adds no pins or installer.

### 3. Check the GPU without downloading models

Set these variables in each new shell after activating your environment:

```bash
export PYTHONPATH="$PWD/upstream${PYTHONPATH:+:$PYTHONPATH}"
export KIMODO_DEVICE=xpu:0
export TEXT_ENCODER_MODE=local
export TEXT_ENCODER_DEVICE=cpu
python preflight.py --demo
```

Omit `--demo` for a CLI-only environment. The check imports the patched
code and native extension, verifies CPU placement with a stand-in encoder,
and runs a small tensor calculation on the selected GPU. It does not test
real weights, motion quality, or model permissions.

### 4. Generate a motion or launch the demo

Once your account has access, use `hf auth login` in your terminal. Keep
the token out of source files. Kimodo downloads weights into the Hugging Face
cache on first use. Check each model's license before using it.

```bash
mkdir -p outputs
kimodo_gen "A person walks forward." --model Kimodo-SOMA-RP-v1.2 \
  --duration 2 --seed 42 --no-postprocess --bvh --output outputs/walk
```

Expect `Using device: xpu:0`, then `outputs/walk.npz` and `outputs/walk.bvh`.
For the local web interface, run this separately:

```bash
SERVER_NAME=127.0.0.1 SERVER_PORT=7860 kimodo_demo --model Kimodo-SOMA-RP-v1.2
```

Open <http://127.0.0.1:7860> after startup. Stop with Ctrl+C.
To start with the robot skeleton, substitute `Kimodo-G1-RP-v1`.

### Undo the changes

From the same root, reverse only the patches you applied:

```bash
git -C upstream apply --reverse --check ../patches/03-demo-ready.patch ../patches/02-llm2vec.patch ../patches/01-intel-xpu.patch
git -C upstream apply --reverse ../patches/03-demo-ready.patch ../patches/02-llm2vec.patch ../patches/01-intel-xpu.patch
```

## Compatibility reports

Reports from other GPUs are welcome. Include the GPU, OS, driver and PyTorch
versions, Kimodo revision, model, and whether preflight, generation and export
worked. Remove personal paths, tokens and private prompts from logs.

## License

Apache-2.0 for this project's contributions. See [LICENSE](LICENSE) and
[NOTICE](NOTICE) for upstream attribution and the MIT notice. Model weights,
datasets and third-party dependencies have their own terms.
