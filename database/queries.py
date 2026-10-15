import aiosqlite
from config import config

class UserDB:
    @staticmethod
    async def add(user_id, full_name, username, referrer_id=None):
        async with aiosqlite.connect(config.DB_NAME) as db:
            cursor = await db.execute("SELECT user_id FROM users WHERE user_id=?", (user_id,))
            if await cursor.fetchone():
                return False
            await db.execute(
                "INSERT INTO users (user_id, full_name, username, referrer_id) VALUES (?,?,?,?)",
                (user_id, full_name, username, referrer_id)
            )
            if referrer_id:
                await db.execute(
                    "UPDATE users SET referrals_count = referrals_count + 1 WHERE user_id=?",
                    (referrer_id,)
                )
            await db.commit()
            return True

    @staticmethod
    async def get(user_id):
        async with aiosqlite.connect(config.DB_NAME) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM users WHERE user_id=?", (user_id,)) as cur:
                return await cur.fetchone()

    @staticmethod
    async def set_language(user_id, lang):
        async with aiosqlite.connect(config.DB_NAME) as db:
            await db.execute("UPDATE users SET language=? WHERE user_id=?", (lang, user_id))
            await db.commit()

    @staticmethod
    async def ban(user_id):
        async with aiosqlite.connect(config.DB_NAME) as db:
            await db.execute("UPDATE users SET is_banned=1 WHERE user_id=?", (user_id,))
            await db.commit()

    @staticmethod
    async def unban(user_id):
        async with aiosqlite.connect(config.DB_NAME) as db:
            await db.execute("UPDATE users SET is_banned=0 WHERE user_id=?", (user_id,))
            await db.commit()

    @staticmethod
    async def is_banned(user_id):
        async with aiosqlite.connect(config.DB_NAME) as db:
            async with db.execute("SELECT is_banned FROM users WHERE user_id=?", (user_id,)) as cur:
                row = await cur.fetchone()
                return row and row[0] == 1

    @staticmethod
    async def count():
        async with aiosqlite.connect(config.DB_NAME) as db:
            async with db.execute("SELECT COUNT(*) FROM users") as cur:
                return (await cur.fetchone())[0]

    @staticmethod
    async def all_ids():
        async with aiosqlite.connect(config.DB_NAME) as db:
            async with db.execute("SELECT user_id FROM users WHERE is_banned=0") as cur:
                return [r[0] for r in await cur.fetchall()]

    @staticmethod
    async def search_users(query, limit=20):
        """Foydalanuvchilarni ism yoki username bo'yicha qidirish (Unicode + kirill normalizatsiya)"""
        import unicodedata
        
        # Kirill → Lotin transliteratsiya jadvali
        _cyr_to_lat = {
            'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e',
            'ё': 'yo', 'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k',
            'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r',
            'с': 's', 'т': 't', 'у': 'u', 'ф': 'f', 'х': 'kh', 'ц': 'ts',
            'ч': 'ch', 'ш': 'sh', 'щ': 'shch', 'ъ': '', 'ы': 'y', 'ь': '',
            'э': 'e', 'ю': 'yu', 'я': 'ya', 'ў': 'o\'', 'қ': 'q', 'ғ': 'g\'',
            'ҳ': 'h',
        }
        
        def normalize(text):
            """Maxsus Unicode va kirill belgilarni oddiy lotin harflarga aylantirish"""
            if not text:
                return ""
            # NFKD normalizatsiya: 𝙳→D, 𝙰→A kabi
            normalized = unicodedata.normalize("NFKD", text).lower()
            # Kirill harflarni lotinga aylantirish
            result = ""
            for ch in normalized:
                if ch in _cyr_to_lat:
                    result += _cyr_to_lat[ch]
                else:
                    result += ch
            return result
        
        async with aiosqlite.connect(config.DB_NAME) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM users ORDER BY full_name ASC") as cur:
                all_users = await cur.fetchall()
        
        # @ bilan boshlasa — username bo'yicha, aks holda — ism bo'yicha
        search_by_username = query.startswith("@")
        q = normalize(query.lstrip("@"))
        results = []
        for u in all_users:
            if search_by_username:
                uname = normalize(u["username"])
                if uname.startswith(q):
                    results.append(u)
            else:
                name = normalize(u["full_name"])
                if name.startswith(q):
                    results.append(u)
            if len(results) >= limit:
                break
        return results

    @staticmethod
    async def get_users_paginated(offset=0, limit=8):
        """Foydalanuvchilarni sahifalab olish"""
        async with aiosqlite.connect(config.DB_NAME) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM users ORDER BY joined_at DESC LIMIT ? OFFSET ?",
                (limit, offset)
            ) as cur:
                return await cur.fetchall()

    @staticmethod
    async def stats_today():
        async with aiosqlite.connect(config.DB_NAME) as db:
            async with db.execute(
                "SELECT COUNT(*) FROM users WHERE DATE(joined_at)=DATE('now')"
            ) as cur:
                return (await cur.fetchone())[0]


class MovieDB:
    @staticmethod
    async def add(code, title, description, genre, year, country, file_id, message_id):
        async with aiosqlite.connect(config.DB_NAME) as db:
            await db.execute(
                """INSERT OR REPLACE INTO movies 
                (code, title, description, genre, year, country, file_id, message_id) 
                VALUES (?,?,?,?,?,?,?,?)""",
                (code, title, description, genre, year, country, file_id, message_id)
            )
            await db.commit()

    @staticmethod
    async def get(code):
        async with aiosqlite.connect(config.DB_NAME) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM movies WHERE code=?", (code,)) as cur:
                return await cur.fetchone()

    @staticmethod
    async def delete(code):
        async with aiosqlite.connect(config.DB_NAME) as db:
            await db.execute("DELETE FROM movies WHERE code=?", (code,))
            await db.execute("DELETE FROM favorites WHERE movie_code=?", (code,))
            await db.execute("DELETE FROM ratings WHERE movie_code=?", (code,))
            await db.commit()

    @staticmethod
    async def increment_views(code):
        async with aiosqlite.connect(config.DB_NAME) as db:
            await db.execute("UPDATE movies SET views=views+1 WHERE code=?", (code,))
            await db.commit()

    @staticmethod
    async def search(query, limit=10):
        async with aiosqlite.connect(config.DB_NAME) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM movies WHERE title LIKE ? OR description LIKE ? LIMIT ?",
                (f"%{query}%", f"%{query}%", limit)
            ) as cur:
                return await cur.fetchall()

    @staticmethod
    async def top(limit=10):
        async with aiosqlite.connect(config.DB_NAME) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM movies ORDER BY views DESC LIMIT ?", (limit,)
            ) as cur:
                return await cur.fetchall()

    @staticmethod
    async def newest(limit=10):
        async with aiosqlite.connect(config.DB_NAME) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM movies ORDER BY added_at DESC LIMIT ?", (limit,)
            ) as cur:
                return await cur.fetchall()

    @staticmethod
    async def by_genre(genre, limit=20):
        async with aiosqlite.connect(config.DB_NAME) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM movies WHERE genre=? ORDER BY views DESC LIMIT ?",
                (genre, limit)
            ) as cur:
                return await cur.fetchall()

    @staticmethod
    async def count():
        async with aiosqlite.connect(config.DB_NAME) as db:
            async with db.execute("SELECT COUNT(*) FROM movies") as cur:
                return (await cur.fetchone())[0]

    @staticmethod
    async def total_views():
        async with aiosqlite.connect(config.DB_NAME) as db:
            async with db.execute("SELECT SUM(views) FROM movies") as cur:
                return (await cur.fetchone())[0] or 0


class FavoriteDB:
    @staticmethod
    async def add(user_id, movie_code):
        async with aiosqlite.connect(config.DB_NAME) as db:
            await db.execute(
                "INSERT OR IGNORE INTO favorites (user_id, movie_code) VALUES (?,?)",
                (user_id, movie_code)
            )
            await db.commit()

    @staticmethod
    async def remove(user_id, movie_code):
        async with aiosqlite.connect(config.DB_NAME) as db:
            await db.execute(
                "DELETE FROM favorites WHERE user_id=? AND movie_code=?",
                (user_id, movie_code)
            )
            await db.commit()

    @staticmethod
    async def is_favorite(user_id, movie_code):
        async with aiosqlite.connect(config.DB_NAME) as db:
            async with db.execute(
                "SELECT 1 FROM favorites WHERE user_id=? AND movie_code=?",
                (user_id, movie_code)
            ) as cur:
                return await cur.fetchone() is not None

    @staticmethod
    async def get_user_favorites(user_id):
        async with aiosqlite.connect(config.DB_NAME) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                """SELECT m.* FROM movies m 
                JOIN favorites f ON m.code = f.movie_code 
                WHERE f.user_id=? ORDER BY f.added_at DESC""",
                (user_id,)
            ) as cur:
                return await cur.fetchall()


class HistoryDB:
    @staticmethod
    async def add(user_id, movie_code):
        async with aiosqlite.connect(config.DB_NAME) as db:
            await db.execute(
                "INSERT INTO history (user_id, movie_code) VALUES (?,?)",
                (user_id, movie_code)
            )
            await db.commit()

    @staticmethod
    async def get_user_history(user_id, limit=10):
        async with aiosqlite.connect(config.DB_NAME) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                """SELECT DISTINCT m.* FROM movies m 
                JOIN history h ON m.code = h.movie_code 
                WHERE h.user_id=? ORDER BY h.viewed_at DESC LIMIT ?""",
                (user_id, limit)
            ) as cur:
                return await cur.fetchall()


class RatingDB:
    @staticmethod
    async def rate(user_id, movie_code, rating):
        async with aiosqlite.connect(config.DB_NAME) as db:
            await db.execute(
                "INSERT OR REPLACE INTO ratings (user_id, movie_code, rating) VALUES (?,?,?)",
                (user_id, movie_code, rating)
            )
            # O'rtacha reytingni hisoblash
            cursor = await db.execute(
                "SELECT AVG(rating), COUNT(*) FROM ratings WHERE movie_code=?",
                (movie_code,)
            )
            avg, count = await cursor.fetchone()
            await db.execute(
                "UPDATE movies SET rating=?, votes=? WHERE code=?",
                (round(avg, 1), count, movie_code)
            )
            await db.commit()


class ChannelDB:
    @staticmethod
    async def add(channel_id, title, url):
        async with aiosqlite.connect(config.DB_NAME) as db:
            await db.execute(
                "INSERT OR IGNORE INTO channels (channel_id, title, url) VALUES (?,?,?)",
                (channel_id, title, url)
            )
            await db.commit()

    @staticmethod
    async def remove(channel_id):
        async with aiosqlite.connect(config.DB_NAME) as db:
            await db.execute("DELETE FROM channels WHERE channel_id=?", (channel_id,))
            await db.commit()

    @staticmethod
    async def all():
        async with aiosqlite.connect(config.DB_NAME) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM channels") as cur:
                return await cur.fetchall()
