import json
import os
import sqlite3
from contextvars import ContextVar
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
from zoneinfo import ZoneInfo

DB_NAME = os.getenv(
    "DATABASE_PATH",
    "/data/sportnect.db" if os.getenv("AMVERA") else "sportnect.db",
)
demo_database = ContextVar("demo_database", default=None)
CLASSIC_SPORT = "classic"
BEACH_SPORT = "beach"


class DemoConnection(sqlite3.Connection):
    def __exit__(self, *exc):
        try:
            return super().__exit__(*exc)
        finally:
            self.close()


def get_db():
    """Подключение к БД."""
    demo_path = demo_database.get()
    conn = sqlite3.connect(demo_path, factory=DemoConnection) if demo_path else sqlite3.connect(DB_NAME)
    if demo_path:
        conn.execute("PRAGMA max_page_count = 1024")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Создание таблиц."""
    with get_db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                tg_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                age INTEGER NOT NULL,
                level TEXT NOT NULL,
                metro TEXT,
                photo_file_id TEXT,
                about TEXT,
                username TEXT,
                moderation_status TEXT NOT NULL DEFAULT 'approved',
                moderation_reason TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS game_applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                game_id INTEGER NOT NULL,
                applicant_tg_id INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'accepted', 'rejected')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT,
                FOREIGN KEY (game_id) REFERENCES games(id) ON DELETE CASCADE,
                FOREIGN KEY (applicant_tg_id) REFERENCES users(tg_id),
                UNIQUE (game_id, applicant_tg_id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS games (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                creator_tg_id INTEGER NOT NULL,
                metro TEXT NOT NULL,
                levels TEXT NOT NULL,
                address TEXT NOT NULL,
                description TEXT,
                photo_file_id TEXT,
                initial_players INTEGER NOT NULL DEFAULT 1,
                open_spots INTEGER NOT NULL DEFAULT 1,
                starts_at TEXT,
                ends_at TEXT,
                status TEXT NOT NULL DEFAULT 'active',
                moderation_reason TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (creator_tg_id) REFERENCES users(tg_id)
            )
            """
        )

        user_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(users)").fetchall()
        }
        for column_name in ("metro", "photo_file_id", "about", "username", "moderation_reason"):
            if column_name not in user_columns:
                conn.execute(f"ALTER TABLE users ADD COLUMN {column_name} TEXT")
        if "moderation_status" not in user_columns:
            conn.execute(
                "ALTER TABLE users ADD COLUMN moderation_status TEXT NOT NULL DEFAULT 'approved'"
            )
        if "has_classic_profile" not in user_columns:
            conn.execute("ALTER TABLE users ADD COLUMN has_classic_profile INTEGER NOT NULL DEFAULT 1")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS beach_profiles (
                tg_id INTEGER PRIMARY KEY REFERENCES users(tg_id) ON DELETE CASCADE,
                name TEXT NOT NULL,
                age INTEGER NOT NULL,
                level TEXT NOT NULL,
                metro TEXT,
                photo_file_id TEXT,
                about TEXT,
                moderation_status TEXT NOT NULL DEFAULT 'pending',
                moderation_reason TEXT
            )
        """)
        conn.execute("""
            CREATE VIEW IF NOT EXISTS sport_profiles AS
            SELECT 'classic' AS sport, tg_id, name, age, level, metro, photo_file_id,
                   about, username, moderation_status, moderation_reason
            FROM users WHERE has_classic_profile = 1
            UNION ALL
            SELECT 'beach', b.tg_id, b.name, b.age, b.level, b.metro, b.photo_file_id,
                   b.about, u.username, b.moderation_status, b.moderation_reason
            FROM beach_profiles b JOIN users u ON u.tg_id = b.tg_id
        """)

        game_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(games)").fetchall()
        }
        if "moderation_reason" not in game_columns:
            conn.execute("ALTER TABLE games ADD COLUMN moderation_reason TEXT")
        if "initial_players" not in game_columns:
            conn.execute("ALTER TABLE games ADD COLUMN initial_players INTEGER NOT NULL DEFAULT 1")
        if "open_spots" not in game_columns:
            conn.execute("ALTER TABLE games ADD COLUMN open_spots INTEGER NOT NULL DEFAULT 1")
        if "starts_at" not in game_columns:
            conn.execute("ALTER TABLE games ADD COLUMN starts_at TEXT")
        if "ends_at" not in game_columns:
            conn.execute("ALTER TABLE games ADD COLUMN ends_at TEXT")
        if "cancellation_reason" not in game_columns:
            conn.execute("ALTER TABLE games ADD COLUMN cancellation_reason TEXT")
        if "sport" not in game_columns:
            conn.execute("ALTER TABLE games ADD COLUMN sport TEXT NOT NULL DEFAULT 'classic' "
                         "CHECK (sport IN ('classic', 'beach'))")

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS game_participants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                game_id INTEGER NOT NULL,
                tg_id INTEGER,
                username TEXT NOT NULL,
                is_organizer INTEGER NOT NULL DEFAULT 0,
                joined_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (game_id) REFERENCES games(id) ON DELETE CASCADE,
                FOREIGN KEY (tg_id) REFERENCES users(tg_id),
                UNIQUE (game_id, username),
                UNIQUE (game_id, tg_id)
            )
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS support_questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_tg_id INTEGER NOT NULL,
                username TEXT,
                question TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'new',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                reviewed_at TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS game_reminders (
                game_id INTEGER NOT NULL,
                recipient_tg_id INTEGER NOT NULL,
                reminder_type TEXT NOT NULL CHECK (reminder_type IN ('24h', '2h')),
                sent_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (game_id, recipient_tg_id, reminder_type),
                FOREIGN KEY (game_id) REFERENCES games(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reporter_tg_id INTEGER NOT NULL,
                target_tg_id INTEGER,
                game_id INTEGER,
                reason TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'new',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                reviewed_at TEXT,
                CHECK (target_tg_id IS NOT NULL OR game_id IS NOT NULL)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS user_blocks (
                blocker_tg_id INTEGER NOT NULL,
                blocked_tg_id INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (blocker_tg_id, blocked_tg_id),
                CHECK (blocker_tg_id != blocked_tg_id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS game_waitlist (
                game_id INTEGER NOT NULL,
                user_tg_id INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (game_id, user_tg_id),
                FOREIGN KEY (game_id) REFERENCES games(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS game_reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                game_id INTEGER NOT NULL,
                reviewer_tg_id INTEGER NOT NULL,
                reviewee_tg_id INTEGER NOT NULL,
                rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
                comment TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE (game_id, reviewer_tg_id, reviewee_tg_id),
                FOREIGN KEY (game_id) REFERENCES games(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS attendance_confirmations (
                game_id INTEGER NOT NULL,
                user_tg_id INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'confirmed', 'declined')),
                requested_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                responded_at TEXT,
                PRIMARY KEY (game_id, user_tg_id),
                FOREIGN KEY (game_id) REFERENCES games(id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS search_preferences (
                user_tg_id INTEGER PRIMARY KEY,
                filter_mode TEXT NOT NULL DEFAULT 'all'
                    CHECK (filter_mode IN ('all', 'metro', 'level', 'both')),
                auto_match INTEGER NOT NULL DEFAULT 0,
                date_filter TEXT NOT NULL DEFAULT 'any',
                min_spots INTEGER NOT NULL DEFAULT 1
            )
            """
        )
        preference_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(search_preferences)").fetchall()
        }
        if "date_filter" not in preference_columns:
            conn.execute("ALTER TABLE search_preferences ADD COLUMN date_filter TEXT NOT NULL DEFAULT 'any'")
        if "min_spots" not in preference_columns:
            conn.execute("ALTER TABLE search_preferences ADD COLUMN min_spots INTEGER NOT NULL DEFAULT 1")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                name TEXT PRIMARY KEY,
                applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        question_columns = {
            row["name"] for row in conn.execute("PRAGMA table_info(support_questions)").fetchall()
        }
        if "username" not in question_columns:
            conn.execute("ALTER TABLE support_questions ADD COLUMN username TEXT")

        conn.commit()


def user_exists(tg_id: int) -> bool:
    """Проверка, зарегистрирован ли пользователь."""
    with get_db() as conn:
        result = conn.execute(
            "SELECT 1 FROM users WHERE tg_id = ? AND has_classic_profile = 1",
            (tg_id,),
        ).fetchone()
        return result is not None


def save_user(
    tg_id: int,
    name: str,
    age: int,
    level: str,
    metro: str,
    photo_file_id: str,
    about: str,
    username: Optional[str],
    *,
    sport: str = CLASSIC_SPORT,
):
    """Сохранение пользователя."""
    with get_db() as conn:
        if sport == BEACH_SPORT:
            conn.execute(
                """INSERT INTO users (tg_id, name, age, level, username, has_classic_profile)
                   VALUES (?, ?, ?, ?, ?, 0)
                   ON CONFLICT(tg_id) DO UPDATE SET username = excluded.username""",
                (tg_id, name, age, level, username),
            )
            conn.execute(
                """INSERT INTO beach_profiles (tg_id, name, age, level, metro, photo_file_id, about)
                   VALUES (?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(tg_id) DO UPDATE SET name = excluded.name, age = excluded.age,
                       level = excluded.level, metro = excluded.metro, photo_file_id = excluded.photo_file_id,
                       about = excluded.about, moderation_status = 'pending', moderation_reason = NULL""",
                (tg_id, name, age, level, metro, photo_file_id, about),
            )
            return
        if sport != CLASSIC_SPORT:
            raise ValueError("invalid sport")
        conn.execute(
            """
            INSERT INTO users (
                tg_id, name, age, level, metro, photo_file_id, about, username,
                moderation_status, moderation_reason
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', NULL)
            ON CONFLICT(tg_id) DO UPDATE SET name = excluded.name, age = excluded.age,
                level = excluded.level, metro = excluded.metro, photo_file_id = excluded.photo_file_id,
                about = excluded.about, username = excluded.username, has_classic_profile = 1,
                moderation_status = 'pending', moderation_reason = NULL
            """,
            (tg_id, name, age, level, metro, photo_file_id, about, username),
        )
        conn.commit()


def update_user_username(tg_id: int, username: Optional[str]):
    with get_db() as conn:
        conn.execute("UPDATE users SET username = ? WHERE tg_id = ?", (username, tg_id))
        conn.commit()


def delete_user_profile(tg_id: int) -> bool:
    """Удаление профиля пользователя и всех связанных с ним данных."""
    with get_db() as conn:
        classic = conn.execute(
            "SELECT 1 FROM users WHERE tg_id = ? AND has_classic_profile = 1", (tg_id,)
        ).fetchone()
        if not classic:
            return False
        conn.execute(
            """DELETE FROM game_applications WHERE applicant_tg_id = ?
               AND game_id IN (SELECT id FROM games WHERE sport = ?)""",
            (tg_id, CLASSIC_SPORT),
        )
        conn.execute(
            """DELETE FROM game_applications WHERE game_id IN (
                   SELECT id FROM games WHERE creator_tg_id = ? AND sport = ?
               )""",
            (tg_id, CLASSIC_SPORT),
        )
        conn.execute("DELETE FROM games WHERE creator_tg_id = ? AND sport = ?", (tg_id, CLASSIC_SPORT))
        conn.execute(
            """UPDATE game_participants SET tg_id = NULL WHERE tg_id = ?
               AND game_id IN (SELECT id FROM games WHERE sport = ?)""",
            (tg_id, CLASSIC_SPORT),
        )
        conn.execute(
            """UPDATE users SET has_classic_profile = 0, name = '', age = 0, level = '',
                   metro = NULL, photo_file_id = NULL, about = NULL,
                   moderation_status = 'approved', moderation_reason = NULL WHERE tg_id = ?""",
            (tg_id,),
        )
        return True


def get_user(tg_id: int, sport: Optional[str] = CLASSIC_SPORT) -> Optional[Dict[str, Any]]:
    """Получение данных пользователя."""
    with get_db() as conn:
        result = conn.execute(
            """SELECT * FROM sport_profiles WHERE tg_id = ? AND (? IS NULL OR sport = ?)
               ORDER BY sport = 'classic' DESC LIMIT 1""",
            (tg_id, sport, sport),
        ).fetchone()
        return dict(result) if result else None


def save_game(
    creator_tg_id: int,
    metro: str,
    levels: list[str],
    address: str,
    description: Optional[str],
    photo_file_id: Optional[str],
    initial_players: int,
    teammate_usernames: list[str],
    open_spots: int,
    starts_at: str,
    ends_at: str,
    *,
    sport: str = CLASSIC_SPORT,
) -> int:
    """Сохранение игры."""
    with get_db() as conn:
        cursor = conn.execute(
            """
            INSERT INTO games (
                creator_tg_id,
                metro,
                levels,
                address,
                description,
                photo_file_id,
                initial_players,
                open_spots,
                starts_at,
                ends_at,
                status,
                moderation_reason,
                sport
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', NULL, ?)
            """,
            (
                creator_tg_id,
                metro,
                json.dumps(levels, ensure_ascii=False),
                address,
                description,
                photo_file_id,
                initial_players,
                open_spots,
                starts_at,
                ends_at,
                sport,
            ),
        )
        game_id = int(cursor.lastrowid)
        creator = conn.execute(
            "SELECT username FROM users WHERE tg_id = ?", (creator_tg_id,)
        ).fetchone()
        creator_username = (creator["username"] if creator else None) or f"id{creator_tg_id}"
        conn.execute(
            """
            INSERT INTO game_participants (game_id, tg_id, username, is_organizer)
            VALUES (?, ?, ?, 1)
            """,
            (game_id, creator_tg_id, creator_username.lower()),
        )
        for username in teammate_usernames:
            normalized = username.lstrip("@").strip().lower()
            if not normalized or normalized == creator_username.lower():
                continue
            registered = conn.execute(
                "SELECT tg_id FROM users WHERE LOWER(username) = ?", (normalized,)
            ).fetchone()
            conn.execute(
                """
                INSERT OR IGNORE INTO game_participants (game_id, tg_id, username)
                VALUES (?, ?, ?)
                """,
                (game_id, registered["tg_id"] if registered else None, normalized),
            )
        conn.commit()
        return game_id


def create_support_question(user_tg_id: int, username: Optional[str], question: str) -> int:
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO support_questions (user_tg_id, username, question) VALUES (?, ?, ?)",
            (user_tg_id, username, question),
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_new_questions() -> list[Dict[str, Any]]:
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT q.*, u.name, COALESCE(u.username, q.username) AS display_username
            FROM support_questions q
            LEFT JOIN users u ON u.tg_id = q.user_tg_id
            WHERE q.status = 'new'
            ORDER BY q.created_at, q.id
            """
        ).fetchall()
        return [dict(row) for row in rows]


def mark_question_reviewed(question_id: int) -> bool:
    with get_db() as conn:
        cursor = conn.execute(
            """
            UPDATE support_questions
            SET status = 'reviewed', reviewed_at = CURRENT_TIMESTAMP
            WHERE id = ? AND status = 'new'
            """,
            (question_id,),
        )
        conn.commit()
        return cursor.rowcount == 1


def get_pending_profiles(sport: Optional[str] = CLASSIC_SPORT) -> list[Dict[str, Any]]:
    with get_db() as conn:
        rows = conn.execute(
            """SELECT * FROM sport_profiles WHERE moderation_status = 'pending' AND (? IS NULL OR sport = ?)
               ORDER BY tg_id, sport""",
            (sport, sport),
        ).fetchall()
        return [dict(row) for row in rows]


def set_profile_moderation_status(tg_id: int, status: str, reason: Optional[str] = None,
                                  *, sport: str = CLASSIC_SPORT) -> bool:
    if status not in ("approved", "rejected"):
        return False
    with get_db() as conn:
        if sport == BEACH_SPORT:
            cursor = conn.execute(
                """UPDATE beach_profiles SET moderation_status = ?, moderation_reason = ?
                   WHERE tg_id = ? AND moderation_status = 'pending'""",
                (status, reason, tg_id),
            )
            return cursor.rowcount == 1
        if sport != CLASSIC_SPORT:
            return False
        cursor = conn.execute(
            """
            UPDATE users
            SET moderation_status = ?, moderation_reason = ?
            WHERE tg_id = ? AND has_classic_profile = 1 AND moderation_status = 'pending'
            """,
            (status, reason, tg_id),
        )
        conn.commit()
        return cursor.rowcount == 1


def get_pending_games(sport: Optional[str] = CLASSIC_SPORT) -> list[Dict[str, Any]]:
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT g.*, u.name AS creator_name, u.username
            FROM games g
            LEFT JOIN sport_profiles u ON u.tg_id = g.creator_tg_id AND u.sport = g.sport
            WHERE g.status = 'pending' AND (? IS NULL OR g.sport = ?)
            ORDER BY g.created_at, g.id
            """,
            (sport, sport),
        ).fetchall()
    games = []
    for row in rows:
        game = dict(row)
        try:
            game["levels"] = json.loads(game["levels"])
        except (TypeError, json.JSONDecodeError):
            game["levels"] = []
        games.append(game)
    return games


def set_game_moderation_status(game_id: int, status: str, reason: Optional[str] = None) -> Optional[int]:
    if status not in ("active", "rejected"):
        return None
    with get_db() as conn:
        game = conn.execute(
            "SELECT creator_tg_id FROM games WHERE id = ? AND status = 'pending'",
            (game_id,),
        ).fetchone()
        if not game:
            return None
        conn.execute(
            "UPDATE games SET status = ?, moderation_reason = ? WHERE id = ?",
            (status, reason, game_id),
        )
        conn.commit()
        return int(game["creator_tg_id"])


def get_active_games(exclude_creator_tg_id: Optional[int] = None,
                     *, sport: str = CLASSIC_SPORT) -> list[Dict[str, Any]]:
    """Получение списка активных игр, при необходимости без игр пользователя."""
    archive_expired_games()
    with get_db() as conn:
        query = """
            SELECT
                g.*,
                u.name AS creator_name
            FROM games g
            LEFT JOIN sport_profiles u ON u.tg_id = g.creator_tg_id AND u.sport = g.sport
            WHERE g.status = 'active' AND g.open_spots > 0 AND g.sport = ?
        """
        params: tuple[Any, ...] = (sport,)
        if exclude_creator_tg_id is not None:
            query += " AND g.creator_tg_id != ?"
            params += (exclude_creator_tg_id,)
        query += " ORDER BY g.created_at DESC, g.id DESC"
        rows = conn.execute(query, params).fetchall()

    games: list[Dict[str, Any]] = []
    for row in rows:
        game = dict(row)
        try:
            game["levels"] = json.loads(game["levels"])
        except (TypeError, json.JSONDecodeError):
            game["levels"] = []
        games.append(game)

    return games


def get_user_games(creator_tg_id: int, archived: bool = False,
                   *, sport: str = CLASSIC_SPORT) -> list[Dict[str, Any]]:
    """Получение игр, созданных конкретным пользователем."""
    archive_expired_games()
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT
                g.*,
                u.name AS creator_name
            FROM games g
            LEFT JOIN sport_profiles u ON u.tg_id = g.creator_tg_id AND u.sport = g.sport
            WHERE g.creator_tg_id = ? AND g.sport = ?
              AND ((? = 1 AND g.status = 'archived') OR (? = 0 AND g.status != 'archived'))
            ORDER BY g.created_at DESC, g.id DESC
            """,
            (creator_tg_id, sport, int(archived), int(archived)),
        ).fetchall()

    games: list[Dict[str, Any]] = []
    for row in rows:
        game = dict(row)
        try:
            game["levels"] = json.loads(game["levels"])
        except (TypeError, json.JSONDecodeError):
            game["levels"] = []
        games.append(game)

    return games


def delete_user_game(game_id: int, creator_tg_id: int) -> bool:
    """Удаление игры только её создателем."""
    with get_db() as conn:
        game = conn.execute(
            "SELECT id FROM games WHERE id = ? AND creator_tg_id = ?",
            (game_id, creator_tg_id),
        ).fetchone()
        if not game:
            return False
        conn.execute("DELETE FROM game_applications WHERE game_id = ?", (game_id,))
        conn.execute("DELETE FROM game_participants WHERE game_id = ?", (game_id,))
        cursor = conn.execute("DELETE FROM games WHERE id = ?", (game_id,))
        conn.commit()
        return cursor.rowcount == 1


def get_game_notification_recipients(game_id: int, creator_tg_id: int) -> list[int]:
    """Пользователи, которых нужно предупредить об отмене игры."""
    with get_db() as conn:
        game = conn.execute(
            "SELECT id FROM games WHERE id = ? AND creator_tg_id = ?",
            (game_id, creator_tg_id),
        ).fetchone()
        if not game:
            return []
        rows = conn.execute(
            """
            SELECT tg_id FROM game_participants
            WHERE game_id = ? AND tg_id IS NOT NULL AND tg_id != ?
            UNION
            SELECT applicant_tg_id FROM game_applications
            WHERE game_id = ? AND status IN ('pending', 'accepted') AND applicant_tg_id != ?
            """,
            (game_id, creator_tg_id, game_id, creator_tg_id),
        ).fetchall()
        return [int(row["tg_id"]) for row in rows]


def get_application_status(game_id: int, applicant_tg_id: int) -> Optional[str]:
    """Получение текущего статуса заявки пользователя на игру."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT status FROM game_applications WHERE game_id = ? AND applicant_tg_id = ?",
            (game_id, applicant_tg_id),
        ).fetchone()
        return str(row["status"]) if row else None


def create_or_reopen_application(game_id: int, applicant_tg_id: int) -> str:
    """Создание заявки или повторное открытие ранее отклонённой заявки."""
    archive_expired_games()
    with get_db() as conn:
        game = conn.execute(
            "SELECT creator_tg_id, open_spots, sport FROM games WHERE id = ? AND status = 'active'",
            (game_id,),
        ).fetchone()
        if not game:
            return "game_not_found"
        applicant = conn.execute(
            "SELECT 1 FROM sport_profiles WHERE tg_id = ? AND sport = ? AND moderation_status = 'approved'",
            (applicant_tg_id, game["sport"]),
        ).fetchone()
        if not applicant:
            return "applicant_not_found"
        if game["creator_tg_id"] == applicant_tg_id:
            return "own_game"
        blocked = conn.execute(
            """
            SELECT 1 FROM user_blocks
            WHERE (blocker_tg_id = ? AND blocked_tg_id = ?)
               OR (blocker_tg_id = ? AND blocked_tg_id = ?)
            """,
            (applicant_tg_id, game["creator_tg_id"], game["creator_tg_id"], applicant_tg_id),
        ).fetchone()
        if blocked:
            return "blocked"
        if game["open_spots"] <= 0:
            return "game_full"
        participant = conn.execute(
            "SELECT 1 FROM game_participants WHERE game_id = ? AND tg_id = ?",
            (game_id, applicant_tg_id),
        ).fetchone()
        if participant:
            return "accepted"

        application = conn.execute(
            "SELECT id, status FROM game_applications WHERE game_id = ? AND applicant_tg_id = ?",
            (game_id, applicant_tg_id),
        ).fetchone()
        if application and application["status"] in ("pending", "accepted"):
            return str(application["status"])
        if application:
            conn.execute(
                """
                UPDATE game_applications
                SET status = 'pending', created_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (application["id"],),
            )
            conn.commit()
            return "reopened"

        conn.execute(
            "INSERT INTO game_applications (game_id, applicant_tg_id) VALUES (?, ?)",
            (game_id, applicant_tg_id),
        )
        conn.commit()
        return "created"


def get_pending_applications_for_game(
    game_id: int, creator_tg_id: int
) -> list[Dict[str, Any]]:
    """Ожидающие заявки доступны только создателю игры."""
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT a.*, u.name, u.age, u.level, u.metro, u.photo_file_id, u.about, u.username
            FROM game_applications a
            JOIN games g ON g.id = a.game_id
            JOIN sport_profiles u ON u.tg_id = a.applicant_tg_id AND u.sport = g.sport
            WHERE a.game_id = ? AND g.creator_tg_id = ? AND a.status = 'pending'
            ORDER BY a.created_at, a.id
            """,
            (game_id, creator_tg_id),
        ).fetchall()
        return [dict(row) for row in rows]


def count_pending_applications(game_id: int, creator_tg_id: int) -> int:
    """Количество ожидающих заявок с проверкой владельца игры."""
    with get_db() as conn:
        row = conn.execute(
            """
            SELECT COUNT(*) AS total
            FROM game_applications a
            JOIN games g ON g.id = a.game_id
            WHERE a.game_id = ? AND g.creator_tg_id = ? AND a.status = 'pending'
            """,
            (game_id, creator_tg_id),
        ).fetchone()
        return int(row["total"])


def set_application_status(application_id: int, creator_tg_id: int, new_status: str) -> str:
    """Обработка pending-заявки только владельцем соответствующей игры."""
    if new_status not in ("accepted", "rejected"):
        return "invalid_status"
    with get_db() as conn:
        application = conn.execute(
            """
            SELECT a.status, a.game_id, a.applicant_tg_id, g.creator_tg_id, g.open_spots,
                   u.username
            FROM game_applications a
            JOIN games g ON g.id = a.game_id
            JOIN users u ON u.tg_id = a.applicant_tg_id
            WHERE a.id = ?
            """,
            (application_id,),
        ).fetchone()
        if not application:
            return "not_found"
        if application["creator_tg_id"] != creator_tg_id:
            return "forbidden"
        if application["status"] != "pending":
            return "already_processed"
        if new_status == "accepted" and application["open_spots"] <= 0:
            return "game_full"
        conn.execute(
            """
            UPDATE game_applications
            SET status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND status = 'pending'
            """,
            (new_status, application_id),
        )
        if new_status == "accepted":
            username = (application["username"] or f"id{application['applicant_tg_id']}").lower()
            conn.execute(
                """
                INSERT OR IGNORE INTO game_participants (game_id, tg_id, username)
                VALUES (?, ?, ?)
                """,
                (application["game_id"], application["applicant_tg_id"], username),
            )
            conn.execute(
                """
                UPDATE games SET open_spots = MAX(open_spots - 1, 0)
                WHERE id = ? AND open_spots > 0
                """,
                (application["game_id"],),
            )
        conn.commit()
        return "updated"


def get_application_for_owner(application_id: int, creator_tg_id: int) -> Optional[Dict[str, Any]]:
    """Данные заявки с обязательной проверкой владельца игры."""
    with get_db() as conn:
        row = conn.execute(
            """
            SELECT a.id, a.game_id, a.applicant_tg_id, a.status,
                   g.creator_tg_id, g.metro, g.address, g.starts_at
            FROM game_applications a
            JOIN games g ON g.id = a.game_id
            WHERE a.id = ? AND g.creator_tg_id = ?
            """,
            (application_id, creator_tg_id),
        ).fetchone()
        return dict(row) if row else None


def get_due_game_reminders() -> list[Dict[str, Any]]:
    """Неотправленные напоминания за 24 часа и 2 часа до активных игр."""
    archive_expired_games()
    with get_db() as conn:
        rows = conn.execute(
            """
            WITH recipients AS (
                SELECT id AS game_id, creator_tg_id AS recipient_tg_id FROM games
                UNION
                SELECT game_id, tg_id FROM game_participants WHERE tg_id IS NOT NULL
            ), due AS (
                SELECT g.id AS game_id, r.recipient_tg_id, g.starts_at,
                       g.metro, g.address,
                       CASE
                           WHEN datetime(g.starts_at) <= datetime('now', '+2 hours') THEN '2h'
                           ELSE '24h'
                       END AS reminder_type
                FROM games g
                JOIN recipients r ON r.game_id = g.id
                WHERE g.status = 'active'
                  AND g.starts_at IS NOT NULL
                  AND datetime(g.starts_at) > datetime('now')
                  AND datetime(g.starts_at) <= datetime('now', '+24 hours')
            )
            SELECT due.*
            FROM due
            LEFT JOIN game_reminders sent
              ON sent.game_id = due.game_id
             AND sent.recipient_tg_id = due.recipient_tg_id
             AND sent.reminder_type = due.reminder_type
            WHERE sent.game_id IS NULL
            """
        ).fetchall()
        return [dict(row) for row in rows]


def mark_game_reminder_sent(game_id: int, recipient_tg_id: int, reminder_type: str) -> None:
    with get_db() as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO game_reminders (game_id, recipient_tg_id, reminder_type)
            VALUES (?, ?, ?)
            """,
            (game_id, recipient_tg_id, reminder_type),
        )
        conn.commit()


def get_game(game_id: int) -> Optional[Dict[str, Any]]:
    archive_expired_games()
    with get_db() as conn:
        row = conn.execute("SELECT * FROM games WHERE id = ?", (game_id,)).fetchone()
        return dict(row) if row else None


def get_game_participants(game_id: int) -> list[Dict[str, Any]]:
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT p.*, u.name, u.age, u.level, u.metro, u.photo_file_id, u.about,
                   u.moderation_status
            FROM game_participants p
            JOIN games g ON g.id = p.game_id
            LEFT JOIN sport_profiles u ON u.tg_id = p.tg_id AND u.sport = g.sport
            WHERE p.game_id = ?
            ORDER BY p.is_organizer DESC, p.joined_at, p.id
            """,
            (game_id,),
        ).fetchall()
        return [dict(row) for row in rows]


def leave_game(game_id: int, tg_id: int) -> str:
    with get_db() as conn:
        game = conn.execute(
            "SELECT creator_tg_id FROM games WHERE id = ?", (game_id,)
        ).fetchone()
        if not game:
            return "not_found"
        if game["creator_tg_id"] == tg_id:
            return "organizer"
        cursor = conn.execute(
            "DELETE FROM game_participants WHERE game_id = ? AND tg_id = ? AND is_organizer = 0",
            (game_id, tg_id),
        )
        if cursor.rowcount != 1:
            return "not_participant"
        conn.execute(
            "UPDATE games SET open_spots = open_spots + 1 WHERE id = ?", (game_id,)
        )
        conn.execute(
            "DELETE FROM game_applications WHERE game_id = ? AND applicant_tg_id = ?",
            (game_id, tg_id),
        )
        conn.commit()
        return "left"


def clear_games_and_applications() -> None:
    with get_db() as conn:
        conn.execute("DELETE FROM game_applications")
        conn.execute("DELETE FROM game_participants")
        conn.execute("DELETE FROM games")
        conn.commit()


def archive_expired_games() -> int:
    with get_db() as conn:
        cursor = conn.execute(
            """
            UPDATE games
            SET status = 'archived'
            WHERE status != 'archived'
              AND ends_at IS NOT NULL
              AND datetime(ends_at) <= datetime('now')
            """
        )
        conn.commit()
        return cursor.rowcount


def get_filtered_active_games(viewer_tg_id: int, *, sport: str = CLASSIC_SPORT) -> list[Dict[str, Any]]:
    games = get_active_games(exclude_creator_tg_id=viewer_tg_id, sport=sport)
    user = get_user(viewer_tg_id, sport)
    with get_db() as conn:
        preference = conn.execute(
            "SELECT filter_mode, date_filter, min_spots FROM search_preferences WHERE user_tg_id = ?",
            (viewer_tg_id,),
        ).fetchone()
        blocked_rows = conn.execute(
            """
            SELECT blocked_tg_id AS tg_id FROM user_blocks WHERE blocker_tg_id = ?
            UNION SELECT blocker_tg_id AS tg_id FROM user_blocks WHERE blocked_tg_id = ?
            """,
            (viewer_tg_id, viewer_tg_id),
        ).fetchall()
    blocked = {int(row["tg_id"]) for row in blocked_rows}
    mode = preference["filter_mode"] if preference and user else "all"
    date_filter = preference["date_filter"] if preference else "any"
    min_spots = int(preference["min_spots"] if preference else 1)
    result = []
    for game in games:
        if game["creator_tg_id"] in blocked:
            continue
        metro_matches = bool(user and game.get("metro") == user.get("metro"))
        level_matches = bool(user and user.get("level") in game.get("levels", []))
        if mode == "metro" and not metro_matches:
            continue
        if mode == "level" and not level_matches:
            continue
        if mode == "both" and not (metro_matches and level_matches):
            continue
        if int(game.get("open_spots", 0)) < min_spots:
            continue
        if date_filter != "any":
            try:
                game_date = datetime.fromisoformat(game["starts_at"]).replace(tzinfo=timezone.utc).astimezone(
                    ZoneInfo("Europe/Moscow")
                ).date()
            except (TypeError, ValueError):
                continue
            today = datetime.now(ZoneInfo("Europe/Moscow")).date()
            expected = today if date_filter == "today" else today + timedelta(days=1)
            if game_date != expected:
                continue
        result.append(game)
    return result


def set_search_preferences(user_tg_id: int, filter_mode: str, auto_match: Optional[bool] = None,
                           date_filter: Optional[str] = None, min_spots: Optional[int] = None) -> None:
    if filter_mode not in ("all", "metro", "level", "both"):
        raise ValueError("invalid filter mode")
    with get_db() as conn:
        current = conn.execute(
            "SELECT auto_match, date_filter, min_spots FROM search_preferences WHERE user_tg_id = ?", (user_tg_id,)
        ).fetchone()
        enabled = int(auto_match) if auto_match is not None else int(current["auto_match"] if current else 0)
        selected_date = date_filter if date_filter is not None else (current["date_filter"] if current else "any")
        selected_spots = min_spots if min_spots is not None else int(current["min_spots"] if current else 1)
        if selected_date not in ("any", "today", "tomorrow") or selected_spots not in (1, 2, 3):
            raise ValueError("invalid search preference")
        conn.execute(
            """
            INSERT INTO search_preferences (user_tg_id, filter_mode, auto_match, date_filter, min_spots)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user_tg_id) DO UPDATE SET filter_mode = excluded.filter_mode,
                auto_match = excluded.auto_match, date_filter = excluded.date_filter,
                min_spots = excluded.min_spots
            """,
            (user_tg_id, filter_mode, enabled, selected_date, selected_spots),
        )
        conn.commit()


def get_search_preferences(user_tg_id: int) -> Dict[str, Any]:
    with get_db() as conn:
        row = conn.execute(
            "SELECT filter_mode, auto_match, date_filter, min_spots FROM search_preferences WHERE user_tg_id = ?",
            (user_tg_id,),
        ).fetchone()
        return dict(row) if row else {"filter_mode": "all", "auto_match": 0, "date_filter": "any", "min_spots": 1}


def get_auto_match_recipients(game_id: int) -> list[int]:
    game = get_game(game_id)
    if not game:
        return []
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT u.tg_id, u.metro, u.level
            FROM sport_profiles u
            JOIN search_preferences p ON p.user_tg_id = u.tg_id
            WHERE p.auto_match = 1 AND u.moderation_status = 'approved' AND u.sport = ?
              AND u.tg_id != ?
              AND NOT EXISTS (
                  SELECT 1 FROM user_blocks b
                  WHERE (b.blocker_tg_id = u.tg_id AND b.blocked_tg_id = ?)
                     OR (b.blocker_tg_id = ? AND b.blocked_tg_id = u.tg_id)
              )
            """,
            (game["sport"], game["creator_tg_id"], game["creator_tg_id"], game["creator_tg_id"]),
        ).fetchall()
    levels = json.loads(game["levels"]) if isinstance(game.get("levels"), str) else game.get("levels", [])
    return [
        int(row["tg_id"])
        for row in rows
        if row["metro"] == game["metro"] or row["level"] in levels
    ]


def get_user_applications(user_tg_id: int, *, sport: str = CLASSIC_SPORT) -> list[Dict[str, Any]]:
    archive_expired_games()
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT a.*, g.sport, g.metro, g.address, g.starts_at, g.ends_at,
                   g.status AS game_status, u.name AS creator_name
            FROM game_applications a
            JOIN games g ON g.id = a.game_id
            LEFT JOIN sport_profiles u ON u.tg_id = g.creator_tg_id AND u.sport = g.sport
            WHERE a.applicant_tg_id = ? AND g.sport = ?
            ORDER BY a.created_at DESC, a.id DESC
            """,
            (user_tg_id, sport),
        ).fetchall()
        return [dict(row) for row in rows]


def create_complaint(reporter_tg_id: int, reason: str, target_tg_id: Optional[int] = None,
                     game_id: Optional[int] = None) -> int:
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO complaints (reporter_tg_id, target_tg_id, game_id, reason) VALUES (?, ?, ?, ?)",
            (reporter_tg_id, target_tg_id, game_id, reason),
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_new_complaints() -> list[Dict[str, Any]]:
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT c.*, reporter.username AS reporter_username,
                   target.username AS target_username
            FROM complaints c
            LEFT JOIN users reporter ON reporter.tg_id = c.reporter_tg_id
            LEFT JOIN users target ON target.tg_id = c.target_tg_id
            WHERE c.status = 'new' ORDER BY c.created_at, c.id
            """
        ).fetchall()
        return [dict(row) for row in rows]


def mark_complaint_reviewed(complaint_id: int) -> bool:
    with get_db() as conn:
        cursor = conn.execute(
            "UPDATE complaints SET status = 'reviewed', reviewed_at = CURRENT_TIMESTAMP WHERE id = ? AND status = 'new'",
            (complaint_id,),
        )
        conn.commit()
        return cursor.rowcount == 1


def block_user(blocker_tg_id: int, blocked_tg_id: int) -> bool:
    if blocker_tg_id == blocked_tg_id:
        return False
    with get_db() as conn:
        cursor = conn.execute(
            "INSERT OR IGNORE INTO user_blocks (blocker_tg_id, blocked_tg_id) VALUES (?, ?)",
            (blocker_tg_id, blocked_tg_id),
        )
        conn.commit()
        return cursor.rowcount == 1


def unblock_user(blocker_tg_id: int, blocked_tg_id: int) -> bool:
    with get_db() as conn:
        cursor = conn.execute(
            "DELETE FROM user_blocks WHERE blocker_tg_id = ? AND blocked_tg_id = ?",
            (blocker_tg_id, blocked_tg_id),
        )
        conn.commit()
        return cursor.rowcount == 1


def get_blocked_users(blocker_tg_id: int) -> list[Dict[str, Any]]:
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT u.tg_id, u.name, u.username FROM user_blocks b
            JOIN users u ON u.tg_id = b.blocked_tg_id
            WHERE b.blocker_tg_id = ? ORDER BY b.created_at DESC
            """,
            (blocker_tg_id,),
        ).fetchall()
        return [dict(row) for row in rows]


def update_game_fields(game_id: int, creator_tg_id: int, **fields: Any) -> bool:
    allowed = {"starts_at", "ends_at", "address", "description", "open_spots", "metro", "photo_file_id"}
    updates = {key: value for key, value in fields.items() if key in allowed}
    if not updates:
        return False
    assignments = ", ".join(f"{key} = ?" for key in updates)
    with get_db() as conn:
        cursor = conn.execute(
            f"UPDATE games SET {assignments} WHERE id = ? AND creator_tg_id = ? AND status IN ('active', 'pending')",
            (*updates.values(), game_id, creator_tg_id),
        )
        conn.commit()
        return cursor.rowcount == 1


def cancel_game(game_id: int, creator_tg_id: int, reason: str) -> bool:
    with get_db() as conn:
        cursor = conn.execute(
            """
            UPDATE games SET status = 'cancelled', cancellation_reason = ?
            WHERE id = ? AND creator_tg_id = ? AND status IN ('active', 'pending')
            """,
            (reason, game_id, creator_tg_id),
        )
        conn.commit()
        return cursor.rowcount == 1


def join_waitlist(game_id: int, user_tg_id: int) -> str:
    with get_db() as conn:
        game = conn.execute(
            "SELECT creator_tg_id, open_spots, status, sport FROM games WHERE id = ?", (game_id,)
        ).fetchone()
        if not game or game["status"] != "active":
            return "not_found"
        if game["creator_tg_id"] == user_tg_id:
            return "own_game"
        if not conn.execute(
            "SELECT 1 FROM sport_profiles WHERE tg_id = ? AND sport = ? AND moderation_status = 'approved'",
            (user_tg_id, game["sport"]),
        ).fetchone():
            return "applicant_not_found"
        if game["open_spots"] > 0:
            return "has_spots"
        cursor = conn.execute(
            "INSERT OR IGNORE INTO game_waitlist (game_id, user_tg_id) VALUES (?, ?)",
            (game_id, user_tg_id),
        )
        conn.commit()
        return "joined" if cursor.rowcount == 1 else "already"


def promote_waitlisted_user(game_id: int) -> Optional[int]:
    with get_db() as conn:
        row = conn.execute(
            """SELECT w.user_tg_id FROM game_waitlist w JOIN games g ON g.id = w.game_id
               JOIN sport_profiles p ON p.tg_id = w.user_tg_id AND p.sport = g.sport
               WHERE w.game_id = ? AND p.moderation_status = 'approved'
               ORDER BY w.created_at, w.user_tg_id LIMIT 1""",
            (game_id,),
        ).fetchone()
        if not row:
            return None
        user_tg_id = int(row["user_tg_id"])
        conn.execute("DELETE FROM game_waitlist WHERE game_id = ? AND user_tg_id = ?", (game_id, user_tg_id))
        conn.execute(
            """
            INSERT INTO game_applications (game_id, applicant_tg_id, status)
            VALUES (?, ?, 'pending')
            ON CONFLICT(game_id, applicant_tg_id) DO UPDATE SET status = 'pending', updated_at = CURRENT_TIMESTAMP
            """,
            (game_id, user_tg_id),
        )
        conn.commit()
        return user_tg_id


def save_review(game_id: int, reviewer_tg_id: int, reviewee_tg_id: int,
                rating: int, comment: Optional[str], *, personal_rating: Optional[int] = None) -> bool:
    if rating < 1 or rating > 5 or reviewer_tg_id == reviewee_tg_id:
        return False
    with get_db() as conn:
        participants = conn.execute(
            "SELECT COUNT(*) AS total FROM game_participants WHERE game_id = ? AND tg_id IN (?, ?)",
            (game_id, reviewer_tg_id, reviewee_tg_id),
        ).fetchone()
        game = conn.execute("SELECT status FROM games WHERE id = ?", (game_id,)).fetchone()
        if not game or game["status"] != "archived" or participants["total"] != 2:
            return False
        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO game_reviews (game_id, reviewer_tg_id, reviewee_tg_id, rating, comment)
            VALUES (?, ?, ?, ?, ?)
            """,
            (game_id, reviewer_tg_id, reviewee_tg_id, rating, comment),
        )
        if personal_rating is not None and cursor.rowcount == 1:
            conn.execute("UPDATE game_reviews SET personal_rating = ? WHERE id = ?", (personal_rating, cursor.lastrowid))
        conn.commit()
        return cursor.rowcount == 1


def get_user_rating(user_tg_id: int, *, sport: str = CLASSIC_SPORT) -> Dict[str, Any]:
    with get_db() as conn:
        row = conn.execute(
            """SELECT ROUND(AVG(r.rating), 1) AS average, COUNT(*) AS total
               FROM game_reviews r JOIN games g ON g.id = r.game_id
               WHERE r.reviewee_tg_id = ? AND g.sport = ?""",
            (user_tg_id, sport),
        ).fetchone()
        games = conn.execute(
            """SELECT COUNT(*) AS total FROM game_participants p JOIN games g ON g.id = p.game_id
               WHERE p.tg_id = ? AND g.sport = ? AND g.status = 'archived'""",
            (user_tg_id, sport),
        ).fetchone()
        return {"average": row["average"], "reviews": int(row["total"]), "games": int(games["total"])}


def get_reviewable_participants(game_id: int, reviewer_tg_id: int) -> list[Dict[str, Any]]:
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT p.tg_id, COALESCE(u.name, p.username) AS name, p.username
            FROM game_participants p JOIN games g ON g.id = p.game_id
            LEFT JOIN sport_profiles u ON u.tg_id = p.tg_id AND u.sport = g.sport
            WHERE p.game_id = ? AND p.tg_id IS NOT NULL AND p.tg_id != ?
              AND NOT EXISTS (SELECT 1 FROM game_reviews r WHERE r.game_id = p.game_id
                  AND r.reviewer_tg_id = ? AND r.reviewee_tg_id = p.tg_id)
            """,
            (game_id, reviewer_tg_id, reviewer_tg_id),
        ).fetchall()
        return [dict(row) for row in rows]


def create_attendance_requests() -> list[Dict[str, Any]]:
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT g.id AS game_id, p.tg_id AS user_tg_id, g.metro, g.address, g.starts_at
            FROM games g JOIN game_participants p ON p.game_id = g.id
            LEFT JOIN attendance_confirmations a ON a.game_id = g.id AND a.user_tg_id = p.tg_id
            WHERE g.status = 'active' AND p.tg_id IS NOT NULL
              AND datetime(g.starts_at) > datetime('now')
              AND datetime(g.starts_at) <= datetime('now', '+4 hours')
              AND a.game_id IS NULL
            """
        ).fetchall()
        result = [dict(row) for row in rows]
        for row in result:
            conn.execute(
                "INSERT OR IGNORE INTO attendance_confirmations (game_id, user_tg_id) VALUES (?, ?)",
                (row["game_id"], row["user_tg_id"]),
            )
        conn.commit()
        return result


def set_attendance(game_id: int, user_tg_id: int, status: str) -> bool:
    if status not in ("confirmed", "declined"):
        return False
    with get_db() as conn:
        cursor = conn.execute(
            """
            UPDATE attendance_confirmations SET status = ?, responded_at = CURRENT_TIMESTAMP
            WHERE game_id = ? AND user_tg_id = ? AND status = 'pending'
            """,
            (status, game_id, user_tg_id),
        )
        conn.commit()
        return cursor.rowcount == 1
