import aiosqlite
import asyncio
import string
import random
import datetime as dt
from typing import List, Any, Dict, Optional
from settings import REF_CODE_LEN

class DataBase:
    def __init__(self, filename: str):
        self.filename = filename
        self.con = None
    
    async def connect(self) -> None:
        self.con = await aiosqlite.connect(self.filename)
        self.con.row_factory = aiosqlite.Row
        await self.con.execute('PRAGMA journal_mode=WAL;')
    
    async def close(self) -> None:
        if self.con:
            await self.con.commit()
            await self.con.close()
    
    async def execute(self, sql: str, parameters = tuple()) -> List[Any]:
        async with self.con.execute(sql, parameters) as cur:
            await self.con.commit()
            result = await cur.fetchall()
            return result

    async def init_db(self) -> None:
        # ✅ ДОБАВЛЕН AWAIT
        await self.execute("""CREATE TABLE IF NOT EXISTS users (
                            id INTEGER PRIMARY KEY,
                            username TEXT UNIQUE NOT NULL,
                            love_usernames TEXT,
                            last_set_love DATETIME,
                            registered DATETIME,
                            last_cmd DATETIME,
                            last_back_love DATETIME,
                            has_vip BOOLEAN DEFAULT FALSE,
                            was_messaged BOOLEAN DEFAULT FALSE,
                            ref_code TEXT,
                            ref_cnt INTEGER DEFAULT 0,
                            was_invited BOOLEAN DEFAULT FALSE
                       )""")
        await self.execute("""CREATE TABLE IF NOT EXISTS suggestions (
                            id INTEGER PRIMARY KEY,
                            txt TEXT NOT NULL,
                            user_id INT NOT NULL,
                            dt DATETIME,
                            FOREIGN KEY (user_id) REFERENCES users(id)
                       )""")
    
    async def check_user(self, user_id: int) -> bool:
        # ✅ ДОБАВЛЕН AWAIT
        result = await self.execute("""SELECT * FROM users WHERE id = ?""", (user_id,))
        return bool(result)

    async def set_last_cmd(self, user_id: int, username: str) -> None:
        # ✅ ДОБАВЛЕН AWAIT
        if await self.check_user(user_id):
            await self.execute("""UPDATE users
                            SET last_cmd = CURRENT_TIMESTAMP
                            WHERE id = ?""", (user_id,))
        else:
            await self.add_user(user_id, username)
    
    async def generate_ref_code(self) -> str:
        return "".join(random.choice(string.ascii_lowercase + string.ascii_uppercase + string.digits) 
                      for _ in range(REF_CODE_LEN))

    async def check_ref_code(self, ref_code: str) -> Optional[int]:
        # ✅ ДОБАВЛЕН AWAIT
        users = await self.execute("""SELECT id FROM users WHERE ref_code = ?""", (ref_code,))
        if not users:
            return None
        return users[0][0]

    async def check_was_invited(self, user_id: int) -> Optional[bool]:
        # ✅ ДОБАВЛЕН AWAIT
        users = await self.execute("""SELECT was_invited FROM users WHERE id = ?""", (user_id,))
        if not users:
            return None
        return bool(users[0][0])
    
    async def add_invited(self, user_id: int, ref_id: int) -> None:
        # ✅ ДОБАВЛЕН AWAIT
        await self.execute("""UPDATE users SET was_invited = TRUE WHERE id = ?""", (user_id,))
        await self.execute("""UPDATE users SET ref_cnt = ref_cnt + 1 WHERE id = ?""", (ref_id,))

    async def get_ref_link(self, user_id: int) -> Optional[str]:
        # ✅ ДОБАВЛЕН AWAIT
        users = await self.execute("""SELECT ref_code FROM users WHERE id = ?""", (user_id,))
        if not users:
            return None
        return f"https://t.me/BackLoveSearchBot?start={users[0][0]}"
    
    async def get_ref_cnt(self, user_id: int) -> Optional[int]:
        # ✅ ДОБАВЛЕН AWAIT
        users = await self.execute("""SELECT ref_cnt FROM users WHERE id = ?""", (user_id,))
        if not users:
            return None
        return users[0][0]

    async def add_user(self, user_id: int, username: str) -> None:
        # ✅ ДОБАВЛЕН AWAIT
        ref_code = await self.generate_ref_code()
        while await self.check_ref_code(ref_code):
            ref_code = await self.generate_ref_code()
        await self.execute("""INSERT OR REPLACE INTO users (id, username, registered, last_cmd, ref_code)
                        VALUES (?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, ?)""", 
                        (user_id, username, ref_code))
    
    async def set_love(self, user_id: int, love_usernames: str) -> None:
        # ✅ ДОБАВЛЕН AWAIT
        await self.execute("""UPDATE users
                        SET love_usernames = ?, last_set_love = CURRENT_TIMESTAMP, was_messaged = FALSE
                        WHERE id = ?""", (love_usernames, user_id))
    
    async def del_love(self, user_id: int) -> None:
        # ✅ ДОБАВЛЕН AWAIT
        await self.execute("""UPDATE users SET love_usernames = '' WHERE id = ?""", (user_id,))
    
    async def get_last_set_love(self, user_id: int) -> Optional[dt.timedelta]:
        # ✅ ДОБАВЛЕН AWAIT
        spam = await self.execute("""SELECT last_set_love FROM users WHERE id = ?""", (user_id,))
        if not spam or not spam[0][0]:
            return None
        last_set_love = dt.datetime.fromisoformat(spam[0][0])
        return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - last_set_love
    
    async def set_last_back_love(self, user_id: int) -> None:
        # ✅ ДОБАВЛЕН AWAIT
        await self.execute("""UPDATE users SET last_back_love = CURRENT_TIMESTAMP WHERE id = ?""", (user_id,))
    
    async def check_love(self, user_id: int) -> Dict[str, Optional[bool]]:
        # ✅ ИСПРАВЛЕНА АСИНХРОННОСТЬ
        users = await self.execute("""SELECT * FROM users WHERE id = ?""", (user_id,))
        result = {}
        if users:
            user = users[0]
            username = user[1]
            love_usernames = user[2].split(";") if user[2] else []
            
            for love_username in love_usernames:
                love_user = await self.execute("""SELECT * FROM users WHERE username = ?""", (love_username,))
                if not love_user or not love_user[0][2]:
                    result[love_username] = None
                elif username in love_user[0][2].split(";"):
                    result[love_username] = True
                    await self.set_last_back_love(user_id)
                    await self.set_last_back_love(love_user[0][0])
                else:
                    result[love_username] = False
        return result
    
    async def get_loving(self, username: str) -> List[str]:
        # ✅ ДОБАВЛЕН AWAIT
        users = await self.execute(f"""SELECT username FROM users WHERE love_usernames LIKE '%{username}%'""")
        return [row[0] for row in users]

    async def get_user_id_by_username(self, username: str) -> Optional[int]:
        # ✅ ДОБАВЛЕН AWAIT
        users = await self.execute("""SELECT id FROM users WHERE username = ?""", (username,))
        return users[0][0] if users else None
    
    async def get_username_by_user_id(self, user_id: int) -> Optional[str]:
        # ✅ ДОБАВЛЕН AWAIT
        users = await self.execute("""SELECT username FROM users WHERE id = ?""", (user_id,))
        return users[0][0] if users else None
    
    async def get_all_users_id(self) -> List[int]:
        # ✅ ДОБАВЛЕН AWAIT
        users = await self.execute("""SELECT id FROM users""")
        return [row[0] for row in users]
    
    async def get_stats(self, days: int) -> Dict[str, int]:
        # ✅ ИСПРАВЛЕНА АСИНХРОННОСТЬ
        res = {"new_users": 0, "active_users": 0, "set_love_cnt": 0, "back_love_cnt": 0}
        users = await self.execute("""SELECT * FROM users""")
        
        for user in users:
            # Обработка дат (индексы зависят от структуры таблицы)
            last_set_love = user[3]
            registered = user[4]
            last_cmd = user[5]
            last_back_love = user[6]
            
            # Конвертация строк в datetime
            if last_set_love:
                last_set_love = dt.datetime.fromisoformat(last_set_love)
            if registered:
                registered = dt.datetime.fromisoformat(registered)
            if last_cmd:
                last_cmd = dt.datetime.fromisoformat(last_cmd)
            if last_back_love:
                last_back_love = dt.datetime.fromisoformat(last_back_love)
            
            now = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
            
            if registered and (now - registered).days <= days:
                res["new_users"] += 1
            if last_cmd and (now - last_cmd).days <= days:
                res["active_users"] += 1
            if last_set_love and (now - last_set_love).days <= days:
                res["set_love_cnt"] += 1
            if last_back_love and (now - last_back_love).days <= days:
                res["back_love_cnt"] += 1
        
        res["back_love_cnt"] //= 2
        return res
    
    async def add_suggestion(self, text: str, user_id: int) -> None:
        # ✅ ДОБАВЛЕН AWAIT
        await self.execute("""INSERT INTO suggestions (txt, user_id, dt)
                        VALUES (?, ?, CURRENT_TIMESTAMP)""", (text, user_id))
    
    async def set_was_messaged(self, user_id: int, value: bool) -> None:
        # ✅ ДОБАВЛЕН AWAIT
        await self.execute("""UPDATE users SET was_messaged = ? WHERE id = ?""", (value, user_id))
    
    async def get_was_messaged(self, user_id: int) -> Optional[bool]:
        # ✅ ДОБАВЛЕН AWAIT
        users = await self.execute("""SELECT was_messaged FROM users WHERE id = ?""", (user_id,))
        return bool(users[0][0]) if users else None
    
    async def reset_love(self, username: str) -> None:
        # ✅ ДОБАВЛЕН AWAIT
        await self.execute("""UPDATE users SET love_usernames = '', last_set_love = NULL WHERE username = ?""", (username,))
