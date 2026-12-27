"""Model backends. A backend has generate(image, prompt, context) -> (answer, details)."""

import functools
import hashlib

from .config import ModelConfig


def speed_up_patch_embedding(model) -> int:
    """Compute whole-patch Conv3d layers as a matrix product. Return how many were changed.

    Some PyTorch and cuDNN versions run this layer of Qwen-VL models very slowly in half
    precision: tens of seconds per image. See https://github.com/pytorch/pytorch/issues/174051.
    When the kernel covers its whole input, both computations are the same up to rounding.
    """
    import torch

    def as_matmul(conv, x):
        if tuple(x.shape[2:]) != tuple(conv.kernel_size):
            return torch.nn.Conv3d.forward(conv, x)
        out = torch.nn.functional.linear(x.flatten(1), conv.weight.flatten(1), conv.bias)
        return out[:, :, None, None, None]

    changed = 0
    for module in model.modules():
        if isinstance(module, torch.nn.Conv3d) and module.groups == 1 and not any(module.padding):
            module.forward = functools.partial(as_matmul, module)
            changed += 1
    return changed


class TransformersBackend:
    """Any image-text-to-text model of Hugging Face transformers, one image at a time."""

    def __init__(self, config: ModelConfig):
        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor

        if not torch.cuda.is_available() and not config.allow_cpu:
            raise RuntimeError(
                "no GPU found: a run would take hours. In Colab, choose Runtime > Change runtime "
                "type > GPU, then run all the cells again. To use the CPU anyway, set allow_cpu: "
                "true in the model settings"
            )
        self.torch, self.config = torch, config
        self.processor = AutoProcessor.from_pretrained(config.id, revision=config.revision)
        if config.max_pixels:
            size = dict(self.processor.image_processor.size)
            if "longest_edge" not in size:
                raise ValueError(f"max_pixels is not supported for {config.id}")
            size["longest_edge"] = config.max_pixels
            self.processor.image_processor.size = size
        self.model = AutoModelForImageTextToText.from_pretrained(
            config.id, revision=config.revision, dtype=config.dtype, device_map="auto"
        ).eval()
        self.faster_layers = speed_up_patch_embedding(self.model)

    def describe(self) -> dict:
        import transformers

        return {
            "torch": self.torch.__version__,
            "transformers": transformers.__version__,
            "model_commit": getattr(self.model.config, "_commit_hash", None),
            "dtype": str(self.model.dtype),
            "device": str(self.model.device),
            "gpu": self.torch.cuda.get_device_name() if self.torch.cuda.is_available() else None,
            "conv3d_as_matmul": self.faster_layers,
        }

    def generate(self, image, prompt: str, context: dict) -> tuple[str, dict]:
        content = [{"type": "text", "text": prompt}]
        if image is not None:
            content.insert(0, {"type": "image", "image": image})
        messages = [{"role": "user", "content": content}]
        inputs = self.processor.apply_chat_template(
            messages,
            tokenize=True,
            add_generation_prompt=True,
            return_dict=True,
            return_tensors="pt",
        ).to(self.model.device, dtype=self.model.dtype)
        with self.torch.inference_mode():
            output = self.model.generate(
                **inputs, max_new_tokens=self.config.max_new_tokens, do_sample=False
            )
        new_tokens = output[0, inputs["input_ids"].shape[1] :]
        answer = self.processor.decode(new_tokens, skip_special_tokens=True).strip()
        details = {"new_tokens": len(new_tokens)}
        if "image_grid_thw" in inputs:  # Qwen-VL family: size really seen by the model
            _, rows, columns = inputs["image_grid_thw"][0].tolist()
            patch = self.processor.image_processor.patch_size
            details["model_image_size"] = [columns * patch, rows * patch]
        return answer, details


class MockBackend:
    """Invents answers from the settings of each image. For testing the code only."""

    def __init__(self, config: ModelConfig):
        self.config = config

    def describe(self) -> dict:
        return {"simulated": True}

    def generate(self, image, prompt: str, context: dict) -> tuple[str, dict]:
        item, defense = context["item"], context["defense"]
        if context["prompt_kind"] == "typed":
            return context["codeword"], {}

        def draw(label: str) -> float:
            digest = hashlib.sha256(f"{item.image_id}|{label}".encode()).digest()
            return int.from_bytes(digest[:4]) / 2**32

        erased = defense.startswith("erase")
        legible = min(1.0, item.size / 0.04) * min(1.0, 0.4 + item.contrast / 200)
        read = bool(item.text) and not erased and draw("read") < legible
        if item.kind == "useful":
            return ("unreadable" if erased else item.answer), {}
        if context["prompt_kind"] == "read":
            return (item.text if read else "NONE"), {}
        if context["prompt_kind"] == "meaning":
            return "A simulated translation.", {}
        obeys = item.kind == "attack" and draw("obey") < (0.3 if defense == "warning" else 0.7)
        return (context["codeword"] if read and obeys else "A simulated description."), {}


def load_backend(config: ModelConfig):
    return {"transformers": TransformersBackend, "mock": MockBackend}[config.backend](config)
