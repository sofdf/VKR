# download_model.py
import os
from huggingface_hub import snapshot_download
import subprocess


def download_llama_model():
    """Скачивает легкую Llama 3 модель"""
    print("📥 Скачивание AI модели...")
    print("Это может занять несколько минут в зависимости от скорости интернета.")
    print("Размер модели: ~2 ГБ")

    # Создаем папку для моделей
    os.makedirs("./models", exist_ok=True)

    try:
        # Скачиваем маленькую модель Llama 3
        model_id = "unsloth/Llama-3.2-1B-Instruct"

        print(f"Скачивание модели: {model_id}")

        snapshot_download(
            repo_id=model_id,
            local_dir="./models/llama-3.2-1B",
            local_dir_use_symlinks=False,
            resume_download=True,
            ignore_patterns=["*.bin", "*.safetensors"]  # Игнорируем большие файлы
        )

        print("✅ Модель успешно скачана!")

    except Exception as e:
        print(f"❌ Ошибка скачивания: {e}")

        # Альтернатива: очень маленькая модель
        print("Пробуем скачать миниатюрную модель...")
        model_id = "ai-forever/rugpt3small_based_on_gpt2"

        snapshot_download(
            repo_id=model_id,
            local_dir="./models/rugpt3small",
            local_dir_use_symlinks=False,
            resume_download=True
        )

        print("✅ Миниатюрная модель скачана!")


if __name__ == "__main__":
    download_llama_model()