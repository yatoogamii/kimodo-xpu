# Tested configuration

These are observations from one Linux setup, not minimum requirements or
version pins. Other GPUs, operating systems and package combinations are
unverified.

| Component | Observed configuration |
| --- | --- |
| GPU | Intel Arc B580, 12 GB |
| Host | AMD Ryzen 5 5600, 32 GB RAM |
| OS | EndeavourOS (Arch Linux), Xe kernel driver |
| Compute stack | Intel Compute Runtime 26.44.40734.8, Intel Graphics Compiler 2.44.5, Level Zero loader 1.34.0 |
| Python / build tools | Python 3.11.18, CMake 3.31.10, pybind11 3.1.0 |
| PyTorch XPU | torch 2.11.0+xpu, torchvision 0.26.0+xpu, torchaudio 2.11.0+xpu |
| Text encoder | Transformers 5.1.0, PEFT 0.22.0, CPU BF16, six OpenMP threads |
| Kimodo | [e1c219c](https://github.com/nv-tlabs/kimodo/tree/e1c219c99b4b94ba48be1fb6a1cbc64ecee4c954) with patches 01 and 02 for native tests |
| Demo dependencies | [Kimodo Viser](https://github.com/nv-tlabs/kimodo-viser/tree/7c82ad8f8640bad9dff8ded5c5eee908eeb08f11), [SOMA-X](https://github.com/NVlabs/SOMA-X/tree/01ab5b5c0876058bd27d34b1607d74b2e55e0cf4) |

## What worked

- **Kimodo-SOMA-RP-v1.2:** CLI generation with cached weights offline,
  NPZ and BVH export. Browser generation with post-processing and a
  six-second BVH download (180 frames).
- **Kimodo-G1-RP-v1:** switching from SOMA to a cached G1 model in the
  browser and generating six seconds of motion.

The README's two-second walking example produced 60 frames at 30 FPS.
One cached run took 30.9 seconds including model loading, of which about
2.8 seconds were the 100 diffusion steps. Peak process RSS was 17.1 GiB;
peak PyTorch XPU allocations were 1.11 GiB. That GPU figure excludes memory
outside PyTorch's allocator. These numbers are not a speed comparison.

## Container checks (v0.1.0-alpha)

On the same Arc B580, the Linux x86-64 image was built with rootless Podman.
Docker Compose 5.8.1 against Podman's API verified the GPU preflight and
write access to both fresh volumes. A separate Podman run with the cached
weights mounted read-only served the web interface and generated a six-second
SOMA animation through a browser. Docker Engine itself and first-time gated
downloads inside the container were not tested.

The Ubuntu 26.04 distribution compute runtime (26.05) aborted at GPU
initialization on this machine. The image uses Intel's 26.44.40734.8 runtime
with GMM 22.10.2 and IGC 2.43.9 instead. Patch 03 prevents generation before
the initial character has finished loading.

## Troubleshooting

- **XPU unavailable:** confirm that your active Python imports an XPU-enabled
  torch build and `torch.xpu.is_available()` is true. Check Level Zero and
  GPU permissions before debugging Kimodo.
- **Missing `torch.jit.script`:** a tested PyTorch 2.16 build lacked this API,
  which the referenced Kimodo skeleton code uses. Check for the API when
  choosing an XPU build.
- **Missing `kimodo.assets` or `inference_device`:** confirm that the
  `PYTHONPATH` example points to the patched checkout, not another Kimodo install.
- **Model switch stalls:** check server logs and available RAM. A first-time
  G1 download exceeded an 18 GiB service limit with SOMA resident. Stopping
  the server and caching the checkpoint separately with
  `hf download nvidia/Kimodo-G1-RP-v1` resolved that case. The successful
  retry also used `HF_HUB_DISABLE_XET=1`, `MALLOC_ARENA_MAX=2` and
  `MALLOC_TRIM_THRESHOLD_=131072` on Linux. These are not required defaults.
- **HTTP 403:** verify access to the exact model requested. Llama approval
  does not grant access to other gated repositories.
