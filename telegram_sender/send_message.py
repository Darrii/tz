import os
import sys
import requests
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}"
MAX_MESSAGE_LENGTH = 4096

#отправляет текст в Telegram-чат. Если текст длиннее 4096 символов — разбивает на части
def send_text(text: str) -> None:
    parts = [text[i:i + MAX_MESSAGE_LENGTH] for i in range(0, len(text), MAX_MESSAGE_LENGTH)]

    for i, part in enumerate(parts, 1):
        response = requests.post(
            f"{TELEGRAM_API}/sendMessage",
            json={"chat_id": CHAT_ID, "text": part}
        )

        if response.status_code == 200:
            print(f"Часть {i}/{len(parts)} отправлена успешно.")
        else:
            error = response.json().get("description", "Неизвестная ошибка")
            print(f"Ошибка при отправке части {i}: {error}")
            sys.exit(1)


#читает текст из файла
def read_file(filepath: str) -> str:
    if not os.path.exists(filepath):
        print(f"Файл не найден: {filepath}")
        sys.exit(1)

    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read().strip()

    if not content:
        print("Файл пустой — нечего отправлять.")
        sys.exit(1)

    return content


#проверяет наличие обязательных переменных окружения
def check_env() -> None:
    if not BOT_TOKEN:
        print("Ошибка: BOT_TOKEN не задан в .env")
        sys.exit(1)
    if not CHAT_ID:
        print("Ошибка: CHAT_ID не задан в .env")
        sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Использование: python send_message.py message.txt")
        sys.exit(1)

    filepath = sys.argv[1]

    check_env()
    text = read_file(filepath)
    send_text(text)
