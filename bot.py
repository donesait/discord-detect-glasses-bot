import asyncio
import os
import tempfile
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

from config import get_settings
from detect_glasses import detect_glasses


settings = get_settings()


intents = discord.Intents.default()
intents.members = True  # нужно для выдачи ролей


class GlassesBot(commands.Bot):
    def __init__(self) -> None:
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self) -> None:
        # Синхронизируем слэш-команды
        await self.tree.sync()


bot = GlassesBot()


@bot.event
async def on_ready() -> None:
    print(f"Бот запущен как {bot.user} (ID: {bot.user.id})")
    print("Готов к работе.")


async def _run_detection(temp_path: str) -> Optional[dict]:
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, detect_glasses, temp_path)


def _attachment_is_image(attachment: discord.Attachment) -> bool:
    if attachment.content_type and attachment.content_type.startswith("image/"):
        return True
    # Дополнительная подстраховка по расширению
    name = attachment.filename.lower()
    return any(name.endswith(ext) for ext in (".jpg", ".jpeg", ".png", ".webp", ".bmp"))


@bot.event
async def on_message(message: discord.Message) -> None:
    # Игнорируем сообщения ботов
    if message.author.bot:
        return

    # Обрабатываем только один конкретный текстовый канал
    if message.channel.id != settings.target_channel_id:
        return

    if not message.attachments:
        return

    # Берём первое изображение из вложений
    image_attachments = [a for a in message.attachments if _attachment_is_image(a)]
    if not image_attachments:
        return

    attachment = image_attachments[0]

    # Сохраняем вложение во временный файл
    suffix = os.path.splitext(attachment.filename)[1] or ".jpg"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp_path = tmp.name

    try:
        await attachment.save(tmp_path)
    except Exception:
        await message.channel.send(
            f"{message.author.mention}, не удалось сохранить изображение. Попробуйте ещё раз."
        )
        try:
            os.remove(tmp_path)
        except OSError:
            pass
        return

    try:
        result = await _run_detection(tmp_path)
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass

    if result is None:
        await message.channel.send(
            f"{message.author.mention}, не удалось определить, есть ли на фото очки. "
            "Проверьте качество фото и попробуйте ещё раз."
        )
        return

    label = str(result.get("label", "")).lower()
    score = float(result.get("score", 0.0))

    # Проверяем уверенность модели
    if score < settings.confidence_threshold:
        await message.channel.send(
            f"{message.author.mention}, модель не уверена в результате "
            f"({score:.0%}). Попробуйте другое фото."
        )
        return

    # Простейшая логика: если в метке встречается 'glass', считаем, что очки есть
    has_glasses = "glass" in label

    guild = message.guild
    if guild is None:
        return

    role_name = (
        settings.role_with_glasses if has_glasses else settings.role_without_glasses
    )

    # Ищем или создаём роль
    role = discord.utils.get(guild.roles, name=role_name)
    if role is None:
        try:
            role = await guild.create_role(name=role_name, reason="Role for glasses bot")
        except discord.Forbidden:
            await message.channel.send(
                f"{message.author.mention}, не удалось создать роль `{role_name}`. "
                "Проверьте права бота."
            )
            return

    try:
        await message.author.add_roles(
            role, reason="Assigned automatically by glasses detection bot"
        )
    except discord.Forbidden:
        await message.channel.send(
            f"{message.author.mention}, я не могу выдать вам роль `{role.name}`. "
            "Проверьте, чтобы моя роль в сервере была выше."
        )
        return

    human_label = "очки" if has_glasses else "нет очков"

    await message.channel.send(
        f"{message.author.mention}, на фото обнаружено: **{human_label}** "
        f"(уверенность: {score:.0%}). Вам выдана роль `{role.name}`."
    )


@bot.tree.command(name="help", description="Показать список команд и возможностей бота")
async def help_command(interaction: discord.Interaction) -> None:
    text = (
        "**Я бот для определения очков на фото.**\n\n"
        "- **Канал работы**: бот реагирует только в одном указанном текстовом канале.\n"
        "- **Как пользоваться**: отправьте в этот канал своё фото с лицом.\n"
        "- **Роли**:\n"
        f"  - Если на фото есть очки — вы получите роль `{settings.role_with_glasses}`.\n"
        f"  - Если очков нет — вы получите роль `{settings.role_without_glasses}`.\n"
        "- **Команда**:\n"
        "  - `/help` — показать эту справку.\n"
    )

    await interaction.response.send_message(text, ephemeral=True)


def main() -> None:
    bot.run(settings.discord_token)


if __name__ == "__main__":
    main()

