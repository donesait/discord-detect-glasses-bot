import os
import sys
from typing import Optional, Dict, Any

from huggingface_hub import InferenceClient


def detect_glasses(image_path: str) -> Optional[Dict[str, Any]]:
    """
    Определяет, есть ли на человеке очки, по пути к изображению.

    Ожидает, что токен HuggingFace API задан в переменной окружения HF_TOKEN.
    Возвращает словарь с ключами 'label' и 'score' или None в случае ошибки.
    """

    hf_token = os.getenv("HF_TOKEN")
    if not hf_token:
        print("Переменная окружения HF_TOKEN не установлена.")
        return None

    client = InferenceClient(api_key=hf_token)

    try:
        output = client.image_classification(
            image_path,
            model="youngp5/eyeglasses_detection",
        )
        if not output:
            print("Модель не вернула результат.")
            return None

        top = output[0]
        print(f"Результат: {top['label']} (уверенность: {top['score']:.2%})")
        return top
    except Exception as e:
        print(f"Ошибка при обращении к модели: {e}")
        return None


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Использование: python detect_glasses.py фото.jpg")
        sys.exit(1)

    image_path = sys.argv[1]
    result = detect_glasses(image_path)
    if result is None:
        print("Не удалось определить наличие очков.")
    else:
        print(result)
