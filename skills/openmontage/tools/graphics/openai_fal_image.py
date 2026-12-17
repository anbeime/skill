"""GPT Image 2.5 and 2.6 via exact fal endpoints."""

from tools.fal_media import FalMedia


class OpenAIFalImage(FalMedia):
    name = "openai_fal_image"
    capability = "image_generation"
    capabilities = ["text_to_image", "image_edit"]
    supports = {
        "image_edit": True,
        "mask": True,
        "multiple_reference_images": True,
        "transparency": True,
    }
    best_for = ["GPT Image 2.5 or 2.6 with an existing fal account"]
    # 2.5 stays first so the default model is unchanged.
    routes = {
        f"gpt-image-{version}-{v}": {
            "generate": f"openai/gpt-image-{version}/{v}/text-to-image",
            "edit": f"openai/gpt-image-{version}/{v}/edit",
        }
        for version in ("2.5", "2.6")
        for v in ("flare", "sunburst")
    }
