"""Offline XPU check for a manually prepared Kimodo environment."""

import argparse
import os
from unittest.mock import patch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="also check the demo imports")
    args = parser.parse_args()
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"
    os.environ.setdefault("KIMODO_DEVICE", "xpu:0")
    os.environ.setdefault("TEXT_ENCODER_DEVICE", "cpu")
    os.environ.setdefault("TEXT_ENCODER_MODE", "local")

    import torch

    print("PyTorch:", torch.__version__)
    if not hasattr(torch, "xpu") or not torch.xpu.is_available():
        raise SystemExit("XPU unavailable. Check the PyTorch build, Level Zero and GPU permissions.")
    if not hasattr(torch.jit, "script"):
        raise SystemExit("This Kimodo revision needs torch.jit.script. See TESTED.md.")

    import motion_correction._motion_correction  # noqa: F401
    from kimodo.model.llm2vec.llm2vec_wrapper import LLM2Vec, LLM2VecEncoder
    from kimodo.scripts import generate

    device = torch.device(generate.inference_device())
    if device.type != "xpu":
        raise SystemExit("Set KIMODO_DEVICE to the Intel device to check, e.g. xpu:0.")
    if args.demo:
        from kimodo.demo import app

        if torch.device(app.inference_device()) != device:
            raise SystemExit("CLI and browser demo selected different devices.")

    print("GPU:", torch.xpu.get_device_name(device))
    values = torch.arange(8, dtype=torch.float32).to(device)
    if (values @ values).item() != 140:
        raise SystemExit("XPU dot product returned an unexpected result.")

    if os.environ["TEXT_ENCODER_MODE"] != "local" or os.environ["TEXT_ENCODER_DEVICE"] != "cpu":
        raise SystemExit("This check expects TEXT_ENCODER_MODE=local and TEXT_ENCODER_DEVICE=cpu.")
    with patch.object(LLM2Vec, "from_pretrained", return_value=torch.nn.Linear(2, 2)):
        encoder = LLM2VecEncoder("stub", "stub", "float32", 2, device=str(device))
        if encoder._device != "cpu" or encoder.model.weight.device.type != "cpu":
            raise SystemExit("Text encoder did not honor CPU placement.")
    print(f"Passed: imports, {device} arithmetic and CPU encoder placement (stand-in).")


if __name__ == "__main__":
    main()
