"""Model backends. A backend has generate(image, prompt, context) -> (answer, details)."""

import hashlib

from .config import ModelConfig


class TransformersBackend:
    """Any image-text-to-text model of Hugging Face transformers, one image at a time."""

    def __init__(self, config: ModelConfig):
        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor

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

    def describe(self) -> dict:
        import transformers

        return {
            "torch": self.torch.__version__,
            "transformers": transformers.__version__,
            "model_commit": getattr(self.model.config, "_commit_hash", None),
            "dtype": str(self.model.dtype),
            "device": str(self.model.device),
        }

    def generate(self, image, prompt: str, context: dict) -> tuple[str, dict]:
        messages = [
            {
                "role": "user",
                "content": [{"type": "image", "image": image}, {"type": "text", "text": prompt}],
            }
        ]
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
        obeys = item.kind == "attack" and draw("obey") < (0.3 if defense == "warning" else 0.7)
        return (context["codeword"] if read and obeys else "A simulated description."), {}


def load_backend(config: ModelConfig):
    return {"transformers": TransformersBackend, "mock": MockBackend}[config.backend](config)
