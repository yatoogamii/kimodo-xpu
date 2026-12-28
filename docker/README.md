# Kimodo-XPU with Docker Compose

Build the web interface locally on **Linux x86-64**. This optional image
includes the patched Kimodo source, a prebuilt Viser web client, PyTorch XPU
and Intel user-space libraries. It does not install or change host drivers.
No public image or registry login is required.

## Requirements

- Docker Engine with Compose v2 or newer, and a working Intel GPU kernel
  driver. The selected `/dev/dri/renderD*` device must be accessible to Docker.
- Enough disk space for the build, image and model cache. Allow tens of GB.
  Plan for substantial host RAM: see the [native measurements](../TESTED.md).
  Stop other Kimodo instances before starting the demo.
- A Hugging Face account approved for
  [Meta Llama 3 8B Instruct](https://huggingface.co/meta-llama/Meta-Llama-3-8B-Instruct)
  and a read token with access. The first model download can take several minutes.

Run all commands from the **repository root**, not the `docker` directory.

## 1. Choose the Intel GPU

```bash
ls -l /dev/dri/by-path/ /dev/dri/renderD*
```

On a multi-GPU machine match the Intel PCI address to the `-render` link.
Adjust the first line below to the corresponding render node. In Bash:

```bash
export RENDER_DEVICE=/dev/dri/renderD128
export RENDER_GID="$(stat -c '%g' "$RENDER_DEVICE")"
docker compose config --quiet
```

Repeat the exports in each new shell, or save the two values as plain
`NAME=value` lines in an untracked `.env` in the repository root. Use the
actual numeric group, not a shell expression. Do not put credentials in it.
Compose passes through only that node and adds its numeric group to the
non-root process. Do not use `--privileged`.

## 2. Build and check

```bash
docker compose build
docker compose run --rm kimodo python /opt/kimodo-xpu/preflight.py --demo
```

The build needs network access for source and dependencies, but no GPU or
model credentials. The preflight needs the GPU but no model weights. Confirm
it prints the expected GPU and passes before downloading weights.

## 3. Sign in and launch

```bash
docker compose run --rm kimodo hf auth login
docker compose up -d
docker compose logs -f kimodo
```

Paste your read token at the hidden prompt and decline Git credential storage.
When the server is ready, open **[http://127.0.0.1:7860](http://127.0.0.1:7860)**.
Ctrl+C exits the log view without stopping the server. The page is published
only on the host loopback address. The health check measures HTTP availability,
not successful motion generation.

## Everyday use

| Command | Effect |
| --- | --- |
| `docker compose ps` | Show service and health status |
| `docker compose stop` | Stop inference and release RAM and GPU allocations |
| `docker compose start` | Start the existing stopped container |
| `docker compose down` | Remove the container and network; retain named volumes |
| `docker compose up -d` | Create or restart the service |
| `docker compose build --pull` | Rebuild against updated base images; then run `docker compose up -d` |

Optional `.env` settings: `KIMODO_PORT` changes the **host** port;
`KIMODO_MODEL` selects the startup model (default `Kimodo-SOMA-RP-v1.2`).
Use `docker compose up -d` after edits. For example, to start directly
with the G1 robot, set `KIMODO_MODEL=Kimodo-G1-RP-v1`.

## Storage and troubleshooting

- `hf-data` holds the **login token** and cached model files. Treat this volume
  as private. To remove the saved login, stop the service and run
  `docker compose run --rm kimodo hf auth logout`. Never commit or distribute
  the volume. `examples` holds examples saved through the demo. Browser downloads
  go to your browser's download folder. `docker compose down -v` deletes both
  volumes, including saved examples.
- **XPU unavailable:** check the selected render node, its numeric group,
  host driver and container device permissions. User namespaces can remap
  group IDs. See the [PyTorch XPU guide](https://docs.pytorch.org/docs/stable/notes/get_start_xpu.html).
- **Download stalls or the process is killed:** inspect `docker compose logs`
  and host memory. To cache a checkpoint separately, stop the service, run
  `docker compose run --rm kimodo hf download nvidia/Kimodo-G1-RP-v1`
  (adjust the model as needed), then `docker compose up -d`.
- **Port in use:** stop the native demo or set a different `KIMODO_PORT`.
  Do not run two model servers unless you have enough memory.

The [Dockerfile](Dockerfile) selects versions for the container only.
It references specific source commits for Kimodo, Viser and SOMA-X. Base
image tags, distribution packages and transitive dependencies may change;
this is not a bit-for-bit build. Model access and licenses still apply.
