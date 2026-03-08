import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


@dataclass
class Settings:
    discord_token: str
    target_channel_id: int
    role_with_glasses: str
    role_without_glasses: str
    confidence_threshold: float


def get_settings() -> Settings:
    discord_token = os.getenv("DISCORD_TOKEN", "").strip()
    if not discord_token:
        raise RuntimeError(
            "DISCORD_TOKEN не задан. Укажите его в файле .env или переменных окружения."
        )

    channel_id_raw = os.getenv("TARGET_CHANNEL_ID", "").strip()
    if not channel_id_raw:
        raise RuntimeError(
            "TARGET_CHANNEL_ID не задан. Укажите ID текстового канала в .env."
        )

    try:
        target_channel_id = int(channel_id_raw)
    except ValueError as exc:
        raise RuntimeError("TARGET_CHANNEL_ID должен быть целым числом.") from exc

    role_with_glasses = os.getenv("ROLE_WITH_GLASSES", "очкарик").strip() or "очкарик"
    role_without_glasses = (
        os.getenv("ROLE_WITHOUT_GLASSES", "глазастик").strip() or "глазастик"
    )

    confidence_threshold_raw = os.getenv("CONFIDENCE_THRESHOLD", "0.5").strip()
    try:
        confidence_threshold = float(confidence_threshold_raw)
    except ValueError as exc:
        raise RuntimeError(
            "CONFIDENCE_THRESHOLD должен быть числом с плавающей точкой."
        ) from exc

    return Settings(
        discord_token=discord_token,
        target_channel_id=target_channel_id,
        role_with_glasses=role_with_glasses,
        role_without_glasses=role_without_glasses,
        confidence_threshold=confidence_threshold,
    )

