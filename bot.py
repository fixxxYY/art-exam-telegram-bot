import argparse
import json
import logging
import os
import random
import re
import time
from getpass import getpass
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4


ROOT = Path(__file__).resolve().parent
QUESTION = "Назови произведение, эпоху и стиль."
START = (
    "Угадай произведение по фото. Назови его, эпоху и стиль, "
    "а потом нажми «Показать ответ».\n\n"
    "/photo — показать карточку."
)
LOG = logging.getLogger("art-exam-bot")


def caption(card):
    answer = (
        f"Название — {card['title']}\n"
        f"Эпоха — {card['epoch']}\n"
        f"Стиль — {card['style']}"
    )
    if card.get("note"):
        answer += "\n\n" + card["note"]
    return answer


def load_cards():
    cards = {}
    rows = json.loads((ROOT / "cards.json").read_text(encoding="utf-8"))
    for row in rows:
        card_id = row["id"]
        if not re.fullmatch(r"[0-9]{3}", card_id) or card_id in cards:
            raise ValueError(f"Неверный или повторяющийся номер карточки {card_id}")
        if any(not row[key].strip() for key in ("title", "epoch", "style")) or len(caption(row)) > 1024:
            raise ValueError(f"Проверь подпись карточки {card_id}")
        photo = ROOT / "photos" / f"{card_id}.jpg"
        if not photo.is_file() or not 0 < photo.stat().st_size <= 10_000_000:
            raise ValueError(f"Проверь фотографию карточки {card_id}")
        cards[card_id] = row
    if not cards:
        raise ValueError("В cards.json нет карточек")
    return cards


def keyboard(text, data):
    return {"inline_keyboard": [[{"text": text, "callback_data": data}]]}


class TelegramError(Exception):
    def __init__(self, code, description, retry_after=0):
        super().__init__(description)
        self.code = code
        self.retry_after = retry_after


class Telegram:
    def __init__(self, token):
        self.base = f"https://api.telegram.org/bot{token}/"

    def call(self, method, params=None, *, photo=None, timeout=25):
        params = params or {}
        if photo is None:
            body = json.dumps(params).encode("utf-8")
            content_type = "application/json"
        else:
            boundary = uuid4().hex
            parts = []
            for name, value in params.items():
                value = json.dumps(value, ensure_ascii=False) if isinstance(value, dict) else str(value)
                parts.append(
                    f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n'
                    f"{value}\r\n".encode("utf-8")
                )
            parts.extend([
                f'--{boundary}\r\nContent-Disposition: form-data; name="photo"; filename="{photo.name}"\r\n'
                'Content-Type: image/jpeg\r\n\r\n'.encode("ascii"),
                photo.read_bytes(),
                f"\r\n--{boundary}--\r\n".encode("ascii"),
            ])
            body = b"".join(parts)
            content_type = f"multipart/form-data; boundary={boundary}"

        request = Request(self.base + method, data=body, headers={"Content-Type": content_type})
        try:
            with urlopen(request, timeout=timeout) as response:
                data = json.load(response)
        except HTTPError as error:
            with error:
                try:
                    data = json.load(error)
                except (ValueError, OSError):
                    raise TelegramError(error.code, f"HTTP {error.code}") from None
        except (URLError, TimeoutError, ConnectionError):
            raise TelegramError(0, "Telegram недоступен. Проверь подключение к интернету.") from None
        except ValueError:
            raise TelegramError(0, "Telegram прислал неожиданный ответ.") from None

        if not data.get("ok"):
            raise TelegramError(
                data.get("error_code", 0), data.get("description", "Ошибка Telegram"),
                data.get("parameters", {}).get("retry_after", 0),
            )
        return data["result"]


class Deck:
    def __init__(self):
        self.remaining = []
        self.last_card = None
        self.message_id = None

    def draw(self, card_ids, previous=None):
        if not self.remaining:
            self.remaining = list(card_ids)
            random.shuffle(self.remaining)
            previous = previous or self.last_card
            if len(self.remaining) > 1 and self.remaining[-1] == previous:
                self.remaining[-1], self.remaining[0] = self.remaining[0], self.remaining[-1]
        return self.remaining[-1]


class Bot:
    def __init__(self, api, cards, username):
        self.api = api
        self.cards = cards
        self.username = username.casefold()
        self.decks = {}

    @staticmethod
    def destination(message):
        dest = {"chat_id": message["chat"]["id"]}
        if message.get("is_topic_message"):
            dest["message_thread_id"] = message["message_thread_id"]
        return dest

    def deck(self, dest):
        key = (dest["chat_id"], dest.get("message_thread_id"))
        if key not in self.decks:
            self.decks[key] = Deck()
        return self.decks[key]

    def send_card(self, dest, previous=None):
        deck = self.deck(dest)
        card_id = deck.draw(self.cards, previous)
        message = self.api.call(
            "sendPhoto",
            {**dest, "caption": QUESTION, "reply_markup": keyboard("Показать ответ", f"answer:{card_id}")},
            photo=ROOT / "photos" / f"{card_id}.jpg",
        )
        deck.remaining.pop()
        deck.last_card = card_id
        deck.message_id = message["message_id"]

    def handle(self, update):
        if "callback_query" in update:
            self.button(update["callback_query"])
            return

        message = update.get("message", {})
        words = message.get("text", "").split()
        if not words:
            return
        command, _, target = words[0].casefold().partition("@")
        if target and target != self.username:
            return

        if command in ("/start", "/help"):
            self.api.call("sendMessage", {
                **self.destination(message),
                "text": START,
                "reply_markup": keyboard("Начать тренировку", "begin"),
            })
        elif command in ("/photo", "/card"):
            self.send_card(self.destination(message))

    def button(self, query):
        confirm = {"callback_query_id": query["id"]}
        message = query.get("message")
        action, _, card_id = query.get("data", "").partition(":")
        if not message or not message.get("date") or (action != "begin" and card_id not in self.cards):
            self.api.call("answerCallbackQuery", {**confirm, "text": "Открой новую карточку командой /photo."})
            return

        dest = self.destination(message)
        if action == "next" and self.deck(dest).message_id not in (None, message["message_id"]):
            self.api.call("answerCallbackQuery", {**confirm, "text": "Более новая карточка уже есть в чате."})
            return
        self.api.call("answerCallbackQuery", confirm)

        if action in ("begin", "next"):
            self.send_card(dest, previous=card_id)
        elif action == "answer":
            try:
                self.api.call("editMessageCaption", {
                    "chat_id": dest["chat_id"],
                    "message_id": message["message_id"],
                    "caption": caption(self.cards[card_id]),
                    "reply_markup": keyboard("Следующая карточка", f"next:{card_id}"),
                })
            except TelegramError as error:
                if error.code != 400 or "message is not modified" not in str(error).lower():
                    raise


def run(token, cards):
    api = Telegram(token)
    bot = Bot(api, cards, api.call("getMe")["username"])
    api.call("setMyCommands", {"commands": [
        {"command": "start", "description": "Начать тренировку"},
        {"command": "photo", "description": "Показать карточку"},
        {"command": "help", "description": "Как пользоваться ботом"},
    ]})
    LOG.info("@%s запущен. Карточек: %s", bot.username, len(cards))
    offset = 0
    while True:
        try:
            updates = api.call("getUpdates", {
                "offset": offset, "timeout": 25, "allowed_updates": ["message", "callback_query"],
            }, timeout=40)
        except TelegramError as error:
            if error.code in (401, 404, 409):
                raise
            LOG.warning("Не удалось получить сообщения. %s", error)
            time.sleep(max(3, error.retry_after))
            continue

        for update in updates:
            try:
                bot.handle(update)
            except TelegramError as error:
                LOG.warning("Не удалось обработать сообщение. %s", error)
                if error.retry_after:
                    time.sleep(error.retry_after)
            offset = update["update_id"] + 1


def main():
    parser = argparse.ArgumentParser(description="Telegram-тренажёр по истории искусства")
    parser.add_argument("--check", action="store_true", help="проверить карточки и выйти")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        cards = load_cards()
        if args.check:
            print(f"Карточки и фотографии проверены: {len(cards)}")
            return 0
        token = os.environ.get("BOT_TOKEN", "").strip()
        if not token:
            token = getpass("Вставь токен от @BotFather и нажми Enter: ").strip()
        if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+", token):
            raise ValueError("Токен должен быть в формате, который выдал @BotFather.")
        run(token, cards)
    except KeyboardInterrupt:
        print("\nБот остановлен.")
    except TelegramError as error:
        if error.code in (401, 404):
            LOG.error("Telegram не принял токен. Проверь токен в @BotFather.")
        elif error.code == 409:
            LOG.error("У токена уже есть запущенный бот или вебхук. Останови другой запуск или отключи вебхук.")
        else:
            LOG.error("%s", error)
        return 1
    except (OSError, ValueError, KeyError) as error:
        LOG.error("%s", error)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
