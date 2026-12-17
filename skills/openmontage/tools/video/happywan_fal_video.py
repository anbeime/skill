"""Alibaba HappyWan (standard and Prime) hosted by fal."""

from tools.fal_media import FalMedia

_OPERATIONS = ("text_to_video", "image_to_video", "reference_to_video")
_MODELS = {"happywan": "", "happywan-prime": "prime/"}


class HappyWanFalVideo(FalMedia):
    name = "happywan_fal_video"
    capability = "video_generation"
    capabilities = list(_OPERATIONS)
    supports = dict.fromkeys(
        [
            *_OPERATIONS,
            "native_audio",
            "reference_video",
            "reference_audio",
            "last_frame",
        ],
        True,
    )
    best_for = ["HappyWan clips up to 45 seconds with native audio, using a fal account"]
    routes = {
        model: {
            op: f"alibaba/happy-wan/{prefix}{op.replace('_', '-')}"
            for op in _OPERATIONS
        }
        for model, prefix in _MODELS.items()
    }
