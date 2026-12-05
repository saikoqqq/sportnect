"""Sportnect local web application and demonstration server."""
import argparse
import base64
import binascii
import json
import re
import secrets
import sqlite3
import tempfile
import time
from http.cookies import SimpleCookie, CookieError
from contextlib import closing, suppress
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Event, Lock, Thread
from urllib.parse import parse_qs, urlsplit
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
WEB_ROOT = ROOT / "dist" if (ROOT / "dist").is_dir() else ROOT
import database as db

db.DB_NAME = str(ROOT / ".local" / "preview.sqlite3")
MOSCOW = ZoneInfo("Europe/Moscow")


SETTINGS = json.loads((ROOT / "settings.json").read_text(encoding="utf-8"))
SPORTS = json.loads((Path(db.__file__).resolve().parent / "sports.json").read_text(encoding="utf-8"))
METRO = SETTINGS["METRO_STATIONS"]
LEVELS = list(SETTINGS["LEVEL_CODES"].values())
ACCOUNTS = {
    101: ("Алексей", "alex_demo"),
    102: ("Михаил", "misha_demo"),
    103: ("Модератор", "moderator_demo"),
    104: ("Новый игрок", "player_demo"),
}
MODERATOR_IDS = frozenset({103})
LOCK = Lock()


@dataclass(frozen=True)
class Identity:
    user_id: int
    name: str
    username: str


class RequestError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def require(condition, message, status=400):
    if not condition:
        raise RequestError(message, status)


def selected_sport(value):
    require(isinstance(value, str) and value in SPORTS, "Выбери вид волейбола.")
    return value


def query(sql, *params):
    with closing(db.get_db()) as conn, conn:
        return [dict(row) for row in conn.execute(sql, params).fetchall()]


def change(sql, *params):
    with closing(db.get_db()) as conn, conn:
        return conn.execute(sql, params).rowcount


def notice(user, message, game=None, kind="info"):
    change("INSERT INTO local_notices (user_id, message, game_id, kind) VALUES (?, ?, ?, ?)",
           user, message, game, kind)


def notify_moderators(message, game=None):
    for moderator in MODERATOR_IDS:
        notice(moderator, message, game)


def game_notice(game, sender, message):
    for recipient in db.get_game_notification_recipients(game, sender):
        notice(recipient, message, game)


def utc_text(value):
    return value.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def setup(*, seed_demo=True, existing_games=False):
    Path(db.demo_database.get() or db.DB_NAME).parent.mkdir(exist_ok=True)
    db.init_db()
    with closing(db.get_db()) as conn, conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS local_chat_rooms (
                game_id INTEGER PRIMARY KEY REFERENCES games(id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS local_chat_messages (
                id INTEGER PRIMARY KEY,
                game_id INTEGER NOT NULL REFERENCES local_chat_rooms(game_id) ON DELETE CASCADE,
                author_id INTEGER NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS local_notices (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL,
                message TEXT NOT NULL,
                game_id INTEGER,
                kind TEXT NOT NULL,
                seen INTEGER NOT NULL DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TRIGGER IF NOT EXISTS local_open_chat_on_accept
            AFTER UPDATE OF status ON game_applications
            WHEN NEW.status = 'accepted' AND OLD.status != 'accepted'
            BEGIN
                INSERT OR IGNORE INTO local_chat_rooms (game_id) VALUES (NEW.game_id);
            END;
        """)
        if existing_games:
            conn.execute("""INSERT OR IGNORE INTO local_chat_rooms (game_id)
                            SELECT g.id FROM games g JOIN game_applications a ON a.game_id = g.id
                            WHERE g.status = 'active' AND a.status = 'accepted'""")
    if not seed_demo or query("SELECT name FROM schema_migrations WHERE name = 'local_demo_seed'"):
        return
    for user, metro, level, age, about in [
        (101, "Войковская", "Средний", 24, "Играю по вечерам, обычно принимающий."),
        (102, "Сокол", "Средний+", 27, "Собираю любительские игры на севере Москвы."),
        (103, "Динамо", "Начальный+", 26, "Тестовый аккаунт модератора."),
    ]:
        name, username = ACCOUNTS[user]
        db.save_user(user, name, age, level, metro, "", about, username)
        db.set_profile_moderation_status(user, "approved")
    for owner, metro, start_hour, offset, spots, levels, address, description, teammates in [
        (102, "Войковская", 19, 1, 2, ["Средний", "Средний+"], "Войковский парк · площадка № 2",
         "Играем 4 на 4. Сетка и мяч есть. Приходи на 10 минут раньше, чтобы размяться.",
         ["igor_demo", "olga_demo", "pavel_demo", "vika_demo", "anton_demo"]),
        (102, "Сокол", 20, 2, 3, ["Начальный", "Начальный+"], "Площадка у метро Сокол",
         "Спокойная игра для начинающих. Возьми воду и сменную обувь.", ["nikita_demo"]),
        (102, "Динамо", 18, 3, 4, ["Средний", "Средний+"], "Спортивная площадка у метро Динамо",
         "Разминаемся вместе, потом играем несколько партий.", []),
        (101, "Водный стадион", 19, 2, 2, ["Средний"], "Площадка у метро Водный стадион",
         "Ищем двух игроков на вечернюю игру.", ["olga_demo"]),
        (101, "Войковская", 17, -2, 0, ["Средний"], "Войковский парк",
         "Тестовая завершённая игра.", ["misha_demo"]),
    ]:
        start = (datetime.now(MOSCOW) + timedelta(days=offset)).replace(hour=start_hour, minute=0, second=0)
        game = db.save_game(owner, metro, levels, address, description, "", len(teammates) + 1,
                            teammates, spots, utc_text(start), utc_text(start + timedelta(hours=2)))
        db.set_game_moderation_status(game, "active")
    change("INSERT INTO schema_migrations (name) VALUES ('local_demo_seed')")


def run_notices():
    for reminder in db.get_due_game_reminders():
        label = {"24h": "24 часа", "2h": "2 часа"}[reminder["reminder_type"]]
        notice(reminder["recipient_tg_id"], f"Напоминание за {label}: игра у метро {reminder['metro']}.",
               reminder["game_id"])
        db.mark_game_reminder_sent(reminder["game_id"], reminder["recipient_tg_id"], reminder["reminder_type"])
    for request in db.create_attendance_requests():
        notice(request["user_tg_id"], f"Ты придёшь на игру у метро {request['metro']}?",
               request["game_id"], "attendance")


def reminder_loop(stop):
    while not stop.wait(60):
        with LOCK:
            run_notices()


def game_card(game, viewer):
    participants = db.get_game_participants(game["id"])
    owner = db.get_user(game["creator_tg_id"], game["sport"])
    viewer_profile = db.get_user(viewer, game["sport"])
    joined = any(person["tg_id"] == viewer for person in participants)
    return {
        **game,
        "levels": json.loads(game["levels"]) if isinstance(game["levels"], str) else game["levels"],
        "creator_name": owner["name"] if owner else "Организатор",
        "creator_username": owner["username"] if owner else None,
        "can_apply": bool(viewer_profile and viewer_profile["moderation_status"] == "approved"),
        "participant_count": len(participants),
        "joined": joined,
        "application_status": db.get_application_status(game["id"], viewer),
        "pending_count": db.count_pending_applications(game["id"], viewer),
        "chat": bool(joined and game["status"] == "active"
                     and query("SELECT 1 FROM local_chat_rooms WHERE game_id = ?", game["id"])),
    }


def accessible_game(game_id, user):
    game = db.get_game(game_id)
    require(game, "Игра не найдена.", 404)
    if game["status"] != "active" and game["creator_tg_id"] != user and user not in MODERATOR_IDS:
        require(game["status"] == "archived" and member(game_id, user), "Игра недоступна.", 403)
    return game


def member(game, user):
    return bool(query("SELECT 1 FROM game_participants WHERE game_id = ? AND tg_id = ?", game, user))


def open_chat(game, user):
    require(game["status"] == "active" and member(game["id"], user)
            and query("SELECT 1 FROM local_chat_rooms WHERE game_id = ?", game["id"]),
            "Чат открыт организатору и участникам после принятия заявки.", 403)


def profile(user, sport):
    record = db.get_user(user, sport)
    return {**record, "rating": db.get_user_rating(user, sport=sport)} if record else None


def dashboard(identity, demo, sport=db.CLASSIC_SPORT):
    user = identity.user_id
    return {
        "account": user, "accounts": ACCOUNTS if demo else None, "moderator": user in MODERATOR_IDS,
        "viewer": {"name": identity.name, "username": identity.username},
        "sport": sport, "sports": {key: item["name"] for key, item in SPORTS.items()},
        "profile": profile(user, sport), "metro": METRO, "levels": LEVELS,
        "level_help": SPORTS[sport]["help"],
        "find": [game_card(game, user) for game in db.get_filtered_active_games(user, sport=sport)],
        "my": [game_card(game, user) for game in db.get_user_games(user, sport=sport)],
        "archive": [game_card(game, user) for game in db.get_user_games(user, archived=True, sport=sport)],
        "applications": db.get_user_applications(user, sport=sport),
        "preferences": db.get_search_preferences(user), "blocks": db.get_blocked_users(user),
        "notices": query("""SELECT n.*, a.status AS attendance_status FROM local_notices n
                            LEFT JOIN attendance_confirmations a ON a.game_id = n.game_id AND a.user_tg_id = n.user_id
                            WHERE n.user_id = ? ORDER BY n.id DESC LIMIT 50""", user),
    }


def value(data, key, maximum, minimum=1):
    entry = data.get(key, "")
    require(isinstance(entry, str) and minimum <= len(entry.strip()) <= maximum,
            f"Проверь длину поля — от {minimum} до {maximum} символов.")
    return entry.strip()


def integer(data, key, minimum, maximum):
    entry = data.get(key)
    require(type(entry) is int and minimum <= entry <= maximum,
            f"Нужно целое число от {minimum} до {maximum}.")
    return entry


def photo(data):
    entry = value(data, "photo", 650000)
    match = re.fullmatch(r"data:image/(?:jpeg|png|webp);base64,([A-Za-z0-9+/=]+)", entry)
    require(match, "Загрузи фотографию в JPEG, PNG или WebP.")
    try:
        base64.b64decode(match[1], validate=True)
    except binascii.Error as error:
        raise RequestError("Не удалось прочитать фотографию.") from error
    return entry


def schedule(data):
    try:
        start = datetime.strptime(f"{data['day']} {data['start']}", "%Y-%m-%d %H:%M").replace(tzinfo=MOSCOW)
        end = datetime.strptime(f"{data['day']} {data['end']}", "%Y-%m-%d %H:%M").replace(tzinfo=MOSCOW)
    except (KeyError, ValueError) as error:
        raise RequestError("Введи дату и время игры.") from error
    require(start > datetime.now(MOSCOW), "Начало игры должно быть в будущем.")
    if end < start:
        end += timedelta(days=1)
    require(end > start, "Время начала и окончания должно отличаться.")
    return {"starts_at": utc_text(start), "ends_at": utc_text(end)}


def set_preferences(user, data):
    mode = data.get("filter_mode")
    date = data.get("date_filter")
    spots = integer(data, "min_spots", 1, 3)
    require(mode in ("all", "metro", "level", "both") and date in ("any", "today", "tomorrow"),
            "Неверные настройки поиска.")
    db.set_search_preferences(user, mode, data.get("auto_match") is True, date, spots)
    return "Настройки сохранены."


def save_profile(user, data, *, username):
    sport = selected_sport(data.get("sport", db.CLASSIC_SPORT))
    current = db.get_user(user, sport)
    require(not current or current["moderation_status"] == "rejected", "Анкета уже отправлена на проверку.")
    require(username, "Для регистрации нужен ник.")
    name, age = value(data, "name", 30), integer(data, "age", 10, 99)
    level, metro = data.get("level"), data.get("metro")
    require(level in LEVELS and metro in METRO, "Выбери уровень и станцию метро.")
    db.save_user(user, name, age, level, metro, photo(data), value(data, "about", 1000), username, sport=sport)
    notify_moderators(f"Новый профиль на проверку · {SPORTS[sport]['name']}.")
    return "Профиль отправлен на проверку."


def create_game(user, data):
    sport = selected_sport(data.get("sport", db.CLASSIC_SPORT))
    profile = db.get_user(user, sport) or {}
    require(profile.get("moderation_status") == "approved",
            "Для создания игры нужен подтверждённый профиль по этому виду волейбола.", 403)
    metro, levels = data.get("metro"), data.get("levels")
    require(metro in METRO and isinstance(levels, list) and levels and all(level in LEVELS for level in levels),
            "Выбери станцию метро и хотя бы один уровень.")
    initial = integer(data, "initial_players", 1, 100)
    spots = integer(data, "open_spots", 1, 100)
    teammates = list(dict.fromkeys(re.split(r"[\s,;]+", value(data, "teammates", 3400, 0).lower().lstrip())))
    teammates = [name.lstrip("@") for name in teammates if name]
    creator_username = (profile.get("username") or "").lower()
    require(len(set(teammates)) == initial - 1
            and all(re.fullmatch(r"[a-z0-9_]{5,32}", name) and name != creator_username for name in teammates),
            f"Введи {initial - 1} уникальных ников других участников.")
    game = db.save_game(user, metro, list(dict.fromkeys(levels)), value(data, "address", 150),
                        value(data, "description", 1000), photo(data), initial, list(dict.fromkeys(teammates)),
                        spots, **schedule(data), sport=sport)
    notify_moderators(f"Новая игра на проверку · {SPORTS[sport]['name']}.", game)
    return "Игра отправлена на проверку."


def application_action(user, kind, data):
    if kind in ("apply", "waitlist"):
        game = accessible_game(integer(data, "game", 1, 2147483647), user)
        require((db.get_user(user, game["sport"]) or {}).get("moderation_status") == "approved",
                "Для заявки нужен подтверждённый профиль по этому виду волейбола.", 403)
        game_id = game["id"]
        if kind == "waitlist":
            require(not member(game_id, user), "Ты уже в составе.")
            require(db.join_waitlist(game_id, user) in ("joined", "already"), "Лист ожидания недоступен.")
            return "Ты в листе ожидания."
        result = db.create_or_reopen_application(game_id, user)
        if result in ("created", "reopened"):
            notice(game["creator_tg_id"], "На твою игру поступила новая заявка.", game_id)
        messages = {
            "created": "Заявка отправлена организатору.", "reopened": "Заявка отправлена повторно.",
            "pending": "Заявка уже отправлена.", "accepted": "Ты уже в составе.",
        }
        if result == "game_full":
            return "Свободных мест больше нет."
        require(result in messages, {"own_game": "Это твоя игра.", "blocked": "Заявка недоступна."}
                .get(result, "Игра недоступна."), 409)
        return messages[result]
    application_id = integer(data, "id", 1, 2147483647)
    application = db.get_application_for_owner(application_id, user)
    require(application, "Заявка недоступна.", 403)
    game_id = application["game_id"]
    require(db.get_game(game_id)["status"] == "active", "Игра уже недоступна.", 409)
    reason = value(data, "reason", 1000) if kind == "reject" else None
    result = db.set_application_status(application_id, user, "accepted" if kind == "accept" else "rejected")
    require(result == "updated", "Свободных мест нет." if result == "game_full" else "Заявка уже обработана.", 409)
    if kind == "accept":
        notice(application["applicant_tg_id"], "Заявка принята. Чат события открыт.", game_id)
        return "Игрок принят. Чат события открыт."
    notice(application["applicant_tg_id"], f"Заявка отклонена. Причина: {reason}", game_id)
    return "Заявка отклонена."


def game_action(user, kind, data):
    game = accessible_game(integer(data, "game", 1, 2147483647), user)
    game_id = game["id"]
    if kind == "leave":
        require(game["status"] == "active" and db.leave_game(game_id, user) == "left",
                "Выйти могут только участники активной игры.", 409)
        notice(game["creator_tg_id"], "Участник вышел. В игре освободилось место.", game_id)
        queued = db.promote_waitlisted_user(game_id)
        if queued:
            notice(queued, "В игре освободилось место. Заявка передана организатору.", game_id)
        return "Ты вышел из игры."
    require(game["creator_tg_id"] == user, "Действие доступно только организатору.", 403)
    if kind == "delete":
        recipients = db.get_game_notification_recipients(game_id, user)
        require(db.delete_user_game(game_id, user), "Игра уже удалена.", 409)
        for recipient in recipients:
            notice(recipient, "Организатор удалил игру.")
        return "Игра удалена."
    if kind == "cancel":
        reason = value(data, "reason", 1000)
        require(db.cancel_game(game_id, user, reason), "Игру больше нельзя отменить.", 409)
        game_notice(game_id, user, f"Организатор отменил игру. Причина: {reason}")
        return "Игра отменена."
    field = data.get("field")
    if field == "schedule":
        updates = schedule(data)
    elif field == "open_spots":
        updates = {field: integer(data, field, 0, 100)}
    elif field == "photo":
        updates = {"photo_file_id": photo(data)}
    else:
        require(field in ("address", "description"), "Неизвестное поле.")
        updates = {field: value(data, field, 150 if field == "address" else 1000)}
    require(db.update_game_fields(game_id, user, **updates), "Игру больше нельзя изменить.", 409)
    if field == "photo":
        return "Фото площадки обновлено."
    game_notice(game_id, user, "Организатор обновил условия игры.")
    if field == "open_spots" and updates[field] > 0:
        queued = db.promote_waitlisted_user(game_id)
        if queued:
            notice(queued, "В игре освободилось место. Заявка передана организатору.", game_id)
    return "Игра обновлена."


def moderation_action(user, data):
    require(user in MODERATOR_IDS, "Раздел доступен только модератору.", 403)
    kind, decision = data.get("kind"), data.get("decision")
    item = integer(data, "id", 1, 2**52 - 1)
    if kind in ("questions", "complaints"):
        done = db.mark_question_reviewed(item) if kind == "questions" else db.mark_complaint_reviewed(item)
        require(done, "Уже просмотрено.", 409)
        return "Отмечено просмотренным."
    require(kind in ("profiles", "games") and decision in ("approve", "reject"), "Неизвестное действие.")
    approved = decision == "approve"
    reason = None if approved else value(data, "reason", 1000)
    if kind == "profiles":
        sport = selected_sport(data.get("sport", db.CLASSIC_SPORT))
        require(db.set_profile_moderation_status(item, "approved" if approved else "rejected", reason, sport=sport),
                "Профиль уже проверен.", 409)
        decision_message = "Профиль подтверждён." if approved else f"Профиль отклонён. Причина: {reason}"
        notice(item, f"{SPORTS[sport]['name']}. {decision_message}")
    else:
        owner = db.set_game_moderation_status(item, "active" if approved else "rejected", reason)
        require(owner, "Игра уже проверена.", 409)
        notice(owner, "Игра подтверждена и опубликована." if approved else f"Игра отклонена. Причина: {reason}", item)
        if approved:
            for recipient in db.get_auto_match_recipients(item):
                notice(recipient, "В поиске появилась игра по твоим настройкам.", item)
    return "Решение сохранено."


def read_api(identity, path, params, *, demo):
    user = identity.user_id
    if path == "state":
        run_notices()
        sport = selected_sport(params.get("sport", [db.CLASSIC_SPORT])[0])
        return dashboard(identity, demo, sport)
    if path == "unread":
        return query("SELECT COUNT(*) AS count FROM local_notices WHERE user_id = ? AND seen = 0", user)[0]
    if path == "moderation":
        require(user in MODERATOR_IDS, "Раздел доступен только модератору.", 403)
        return {"profiles": db.get_pending_profiles(sport=None),
                "games": [game_card(game, user) for game in db.get_pending_games(sport=None)],
                "questions": db.get_new_questions(), "complaints": db.get_new_complaints()}
    game = accessible_game(int(params.get("id", ["0"])[0]), user)
    if path == "chat":
        open_chat(game, user)
        return query("""SELECT m.*, COALESCE(u.name, 'Игрок') AS name FROM local_chat_messages m
                        LEFT JOIN sport_profiles u ON u.tg_id = m.author_id AND u.sport = ?
                        WHERE m.game_id = ? AND m.id > ? ORDER BY m.id LIMIT 100""",
                     game["sport"], game["id"], int(params.get("after", ["0"])[0]))
    if path == "game":
        joined = member(game["id"], user)
        return {"game": game_card(game, user), "participants": db.get_game_participants(game["id"]),
                "pending": db.get_pending_applications_for_game(game["id"], user),
                "reviewable": db.get_reviewable_participants(game["id"], user)
                if joined and game["status"] == "archived" else [],
                "waiting": bool(query("SELECT 1 FROM game_waitlist WHERE game_id = ? AND user_tg_id = ?",
                                      game["id"], user))}
    raise RequestError("Раздел не найден.", 404)


def write_api(identity, path, data):
    user = identity.user_id
    if path == "profile":
        return save_profile(user, data, username=identity.username)
    if path == "create":
        return create_game(user, data)
    if path == "preferences":
        return set_preferences(user, data)
    if path in ("apply", "waitlist", "accept", "reject"):
        return application_action(user, path, data)
    if path in ("edit", "leave", "cancel", "delete"):
        return game_action(user, path, data)
    if path == "moderate":
        return moderation_action(user, data)
    if path == "question":
        db.create_support_question(user, identity.username, value(data, "text", 1000))
        notify_moderators("Пользователь задал вопрос.")
        return "Вопрос отправлен модераторам."
    if path in ("block", "unblock"):
        target = integer(data, "target", 1, 2**52 - 1)
        require(target != user and db.get_user(target, sport=None), "Пользователь недоступен.")
        if path == "block":
            db.block_user(user, target)
        else:
            db.unblock_user(user, target)
        return "Чёрный список обновлён."
    if path == "seen":
        change("UPDATE local_notices SET seen = 1 WHERE user_id = ?", user)
        return ""
    game_id = data.get("game")
    require(game_id is None or type(game_id) is int, "Игра не найдена.")
    game = accessible_game(game_id, user) if game_id is not None else None
    if path == "report":
        target = data.get("target")
        require(target is None or (type(target) is int and target != user and db.get_user(target, sport=None)),
                "Пользователь недоступен.")
        require(game or target, "Выбери игру или игрока.")
        db.create_complaint(user, value(data, "reason", 1000), target_tg_id=target, game_id=game_id)
        return "Жалоба отправлена модераторам."
    require(game, "Игра не найдена.", 404)
    if path == "chat":
        open_chat(game, user)
        change("INSERT INTO local_chat_messages (game_id, author_id, message) VALUES (?, ?, ?)",
               game_id, user, value(data, "text", 2000))
        return ""
    if path == "review":
        personal = integer(data, "personal_rating", 1, 5) if db.demo_database.get() else None
        require(db.save_review(game_id, user, integer(data, "target", 1, 2**52 - 1),
                               integer(data, "rating", 1, 5), value(data, "text", 1000, 0), personal_rating=personal),
                "Отзыв недоступен или уже оставлен.", 409)
        return "Отзыв сохранён."
    if path == "attendance":
        require(game["status"] == "active" and member(game_id, user)
                and db.set_attendance(game_id, user, data.get("status")), "Подтверждение недоступно.", 409)
        return "Ответ сохранён."
    raise RequestError("Действие не найдено.", 404)


DEMO_DIR = tempfile.TemporaryDirectory(prefix="sportnects-demo-")
DEMO_SESSIONS = {}
DEMO_LOCK = Lock()


def seed_demo_review_game(guest, sport):
    teammate = db.get_user(101, "classic")
    if sport != "classic" and not db.get_user(101, sport):
        db.save_user(101, teammate["name"], 24, "Средний", "Войковская", "",
                     "Играю по вечерам.", teammate["username"], sport=sport)
        db.set_profile_moderation_status(101, "approved", sport=sport)
    end = datetime.now(timezone.utc) - timedelta(days=1)
    game = db.save_game(guest, "Войковская", ["Средний"], "Вчерашняя игра · Войковский парк",
                        "Демо завершённой игры. Можно оценить партнёра по команде.", "",
                        2, [teammate["username"]], 0, utc_text(end - timedelta(hours=2)), utc_text(end), sport=sport)
    change("UPDATE games SET status = 'archived' WHERE id = ?", game)


def demo_rating(user, sport):
    return query("""SELECT ROUND(AVG(r.rating), 1) AS skill, ROUND(AVG(r.personal_rating), 1) AS personal
                    FROM game_reviews r JOIN games g ON g.id = r.game_id
                    WHERE r.reviewee_tg_id = ? AND g.sport = ?""", user, sport)[0]


def demo_request(cookie_value, action, params, data):
    cookie = SimpleCookie()
    try:
        cookie.load(cookie_value)
    except CookieError:
        pass
    session = cookie.get("sportnects_demo")
    key = session.value if session else ""
    with DEMO_LOCK:
        now = time.monotonic()
        for expired in [k for k, last in DEMO_SESSIONS.items() if now - last > 3600]:
            (Path(DEMO_DIR.name) / expired).unlink(missing_ok=True)
            del DEMO_SESSIONS[expired]
        fresh = key not in DEMO_SESSIONS
        if fresh:
            require(action == "state" and data is None, "Обнови страницу, чтобы начать показ.", 401)
            require(len(DEMO_SESSIONS) < 48, "Все демосеансы заняты. Попробуй позже.", 503)
            key = secrets.token_urlsafe(24)
        DEMO_SESSIONS[key] = now
        token = db.demo_database.set(str(Path(DEMO_DIR.name) / key))
        try:
            if fresh:
                setup()
                change("ALTER TABLE game_reviews ADD COLUMN personal_rating INTEGER CHECK(personal_rating BETWEEN 1 AND 5)")
            guest = Identity(104, *ACCOUNTS[104])
            if data is None:
                result = read_api(guest, action, params, demo=False)
                if action == "state" and result["profile"]:
                    result["profile"]["demo_rating"] = demo_rating(guest.user_id, result["sport"])
                    result["archive"] = [game_card(g, guest.user_id) for g in query(
                        """SELECT g.* FROM games g JOIN game_participants p ON p.game_id = g.id
                           WHERE p.tg_id = ? AND g.status = 'archived' AND g.sport = ?
                           ORDER BY g.ends_at DESC""", guest.user_id, result["sport"])]
                if action == "game":
                    for player in result["participants"]:
                        player["demo_rating"] = demo_rating(player["tg_id"], result["game"]["sport"])
            else:
                message = write_api(guest, action, data)
                if action == "profile":
                    db.set_profile_moderation_status(104, "approved", sport=selected_sport(data.get("sport")))
                    seed_demo_review_game(guest.user_id, data["sport"])
                    message = "В демоверсии анкета подтверждена автоматически."
                result = {"message": message}
            return key, result
        finally:
            db.demo_database.reset(token)


class Handler(SimpleHTTPRequestHandler):
    timeout = 15

    def end_headers(self):
        if getattr(self, "demo_cookie", None):
            self.send_header("Set-Cookie", self.demo_cookie)
            self.demo_cookie = None
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data: blob:; base-uri 'none'; frame-ancestors 'none'",
        )
        self.send_header("Referrer-Policy", "no-referrer")
        super().end_headers()

    def respond(self, body, content_type, status=HTTPStatus.OK):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            with suppress(BrokenPipeError, ConnectionResetError):
                self.wfile.write(body)

    def json_response(self, payload, status=HTTPStatus.OK):
        self.respond(json.dumps(payload, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8", status)

    def get_identity(self):
        user = int(self.headers.get("X-Preview-Account", "0"))
        require(user in ACCOUNTS, "Выбери тестовый аккаунт.", 401)
        name, username = ACCOUNTS[user]
        return Identity(user, name, username)

    def check_host(self):
        host = self.headers.get("Host", "")
        port = self.server.server_port
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        require(host in hosts, "Недоступный адрес.", 403)
        return host

    def api(self, post=False, demo=False):
        url = urlsplit(self.path)
        try:
            host = self.check_host()
            if post:
                origin = f"http://{host}"
                require(self.headers.get("Origin") in (None, origin), "Недоступный источник.", 403)
                require(self.headers.get_content_type() == "application/json", "Ожидался JSON.", 415)
            identity = None if demo else self.get_identity()
            action = url.path.removeprefix("/demo/api/" if demo else "/api/")
            params = parse_qs(url.query)
            if post:
                count = int(self.headers.get("Content-Length", "0"))
                require(0 < count <= 750000, "Слишком большой запрос.", 413)
                data = json.loads(self.rfile.read(count))
                require(isinstance(data, dict), "Неверный формат запроса.")
            if demo:
                key, result = demo_request(self.headers.get("Cookie", ""), action, params, data if post else None)
                self.demo_cookie = f"sportnects_demo={key}; Path=/demo; HttpOnly; SameSite=Strict"
                self.json_response(result)
                return
            with LOCK:
                db.archive_expired_games()
                result = ({"message": write_api(identity, action, data)} if post
                          else read_api(identity, action, params, demo=True))
            self.json_response(result)
        except RequestError as error:
            self.json_response({"error": str(error)}, error.status)
        except sqlite3.OperationalError as error:
            if not demo or "full" not in str(error):
                raise
            self.json_response({"error": "Демосеанс заполнен."}, 413)
        except (ValueError, TypeError):
            self.json_response({"error": "Неверные данные запроса."}, 400)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path in ("/demo", "/demo/"):
            html = (WEB_ROOT / "index.html").read_text(encoding="utf-8").replace(
                "<!-- Demo mode -->", '<meta name="sportnect-demo" content="1">'
            ).replace('href="styles.css', 'href="/styles.css').replace('src="app.js', 'src="/app.js')
            self.respond(html.encode("utf-8"), "text/html; charset=utf-8")
        elif path.startswith("/demo/api/"):
            self.api(demo=True)
        elif self.path.startswith("/api/"):
            self.api()
        elif path == "/healthz":
            self.respond(b"OK", "text/plain")
        elif path not in ("/", "/index.html", "/app.js", "/styles.css"):
            self.send_error(404)
        else:
            super().do_GET()

    def do_HEAD(self):
        self.do_GET()

    def do_POST(self):
        if self.path.startswith("/demo/api/"):
            self.api(post=True, demo=True)
        elif self.path.startswith("/api/"):
            self.api(post=True)
        else:
            self.send_error(404)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Локальное веб-приложение Sportnect")
    parser.add_argument("--port", type=int, default=8765, help="Локальный порт (по умолчанию 8765)")
    args = parser.parse_args(argv)
    setup()
    handler = partial(Handler, directory=WEB_ROOT)
    with ThreadingHTTPServer(("127.0.0.1", args.port), handler) as server:
        print(f"Демонстрация Sportnect: http://127.0.0.1:{server.server_port}/demo/", flush=True)
        stop = Event()
        worker = Thread(target=reminder_loop, args=(stop,), daemon=True)
        worker.start()
        try:
            with suppress(KeyboardInterrupt):
                server.serve_forever()
        finally:
            stop.set()
            worker.join()


if __name__ == "__main__":
    main()
