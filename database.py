import sqlite3
import string
import random
import datetime as dt
from typing import List, Any, Dict
from settings import REF_CODE_LEN


class DataBase:
    def __init__(self, filename: str):
        self.filename = filename
        self.init_db()
    
    def execute(self, sql: str, parameters = tuple()) -> List[Any]:
        con = sqlite3.connect(self.filename)
        cur = con.cursor()
        res = cur.execute(sql, parameters).fetchall()
        con.commit()
        con.close()
        return res

    def init_db(self) -> None:
        self.execute("""CREATE TABLE IF NOT EXISTS users (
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
        self.execute("""CREATE TABLE IF NOT EXISTS suggestions (
                            id INTEGER PRIMARY KEY,
                            txt TEXT NOT NULL,
                            user_id INT NOT NULL,
                            dt DATETIME,
                            FOREIGN KEY (user_id) REFERENCES users(id)
                       )""")
    
    def check_user(self, user_id: int) -> bool:
        return bool(self.execute("""SELECT * FROM users WHERE id = ?""", (user_id,)))

    def set_last_cmd(self, user_id: int, username: str) -> bool:
        if self.check_user(user_id):
            self.execute("""UPDATE users
                            SET last_cmd = CURRENT_TIMESTAMP
                            WHERE id = ?""", (user_id,))
        else:
            self.add_user(user_id, username)
    
    def generate_ref_code(self) -> str:
        return "".join(random.choice(string.ascii_lowercase + string.ascii_uppercase + string.digits) for _ in range(REF_CODE_LEN))

    def check_ref_code(self, ref_code: str) -> int | None:
        users = self.execute("""SELECT id FROM users
                                WHERE ref_code = ?""", (ref_code,))
        if not users:
            return
        return users[0][0]

    def check_was_invited(self, user_id: int) -> bool | None:
        users = self.execute("""SELECT was_invited FROM users
                                WHERE id = ?""", (user_id,))
        if not users:
            return
        return users[0][0]
    
    def add_invited(self, user_id: int, ref_id: int) -> None:
        self.execute("""UPDATE users
                        SET was_invited = TRUE
                        WHERE id = ?""", (user_id,))
        self.execute("""UPDATE users
                        SET ref_cnt = ref_cnt + 1
                        WHERE id = ?""", (ref_id,))

    def get_ref_link(self, user_id: int) -> str | None:
        users = self.execute("""SELECT ref_code FROM users
                                WHERE id = ?""", (user_id,))
        if not users:
            return None
        return f"https://t.me/BackLoveSearchBot?start={users[0][0]}"
    
    def get_ref_cnt(self, user_id: int) -> int | None:
        users = self.execute("""SELECT ref_cnt FROM users
                                WHERE id = ?""", (user_id,))
        if not users:
            return None
        return users[0][0]

    def add_user(self, user_id: int, username: str) -> None:
        ref_code = self.generate_ref_code()
        while self.check_ref_code(ref_code):
            ref_code = self.generate_ref_code()
        self.execute("""INSERT OR REPLACE INTO users (id, username, registered, last_cmd, ref_code)
                        VALUES (?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, ?)""", (user_id, username, ref_code))
    
    def set_love(self, user_id: int, love_usernames: str) -> None:
        self.execute("""UPDATE users
                        SET love_usernames = ?, last_set_love = CURRENT_TIMESTAMP, was_messaged = FALSE
                        WHERE id = ?""", (love_usernames, user_id))
    
    def del_love(self, user_id: int) -> None:
        self.execute("""UPDATE users
                        SET love_usernames = ''
                        WHERE id = ?""", (user_id,))
    
    def get_last_set_love(self, user_id: int) -> dt.timedelta | None:
        spam = self.execute("""SELECT last_set_love FROM users
                               WHERE id = ?""", (user_id,))
        if not spam:
            return
        last_set_love = spam[0][0]
        if last_set_love is None:
            return
        last_set_love = dt.datetime.fromisoformat(last_set_love)
        return (dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - last_set_love)
    
    def set_last_back_love(self, user_id: int) -> None:
        self.execute("""UPDATE users
                        SET last_back_love = CURRENT_TIMESTAMP
                        WHERE id = ?""", (user_id,))
    
    def check_love(self, user_id: int) -> Dict[str, bool | None]:
        """Возвращает словарь, в котором ключи - love_usernames, значения - есть ли ответная любовь
           None - пользователя нет в базе данных или его поле love_usernames пустое, False - нет ответной любви, True - есть"""

        users = self.execute("""SELECT * FROM users
                               WHERE id = ?""", (user_id,))
        result = {}
        if users:
            user = users[0]
            username = user[1]
            love_usernames = user[2].split(";")

            for love_username in love_usernames:
                love_user = self.execute("""SELECT * FROM users
                                            WHERE username = ?""", (love_username,))
                if not love_user or not love_user[0][2]:
                    result[love_username] = None
                elif username in love_user[0][2].split(";"):
                    result[love_username] = True
                    self.set_last_back_love(user_id)
                    self.set_last_back_love(love_user[0][0])
                else:
                    result[love_username] = False
        return result
    
    def get_loving(self, username: str) -> List[str]:
        users = self.execute(f"""SELECT username FROM users
                                WHERE love_usernames LIKE '%{username}%'""")
        return list(map(lambda x: x[0], users))

    def get_user_id_by_username(self, username: str) -> int | None:
        users = self.execute("""SELECT id FROM users
                                WHERE username = ?""", (username,))
        if not users:
            return
        else:
            return users[0][0]
    
    def get_username_by_user_id(self, user_id: int) -> str | None:
        users = self.execute("""SELECT username FROM users
                                WHERE id = ?""", (user_id,))
        if not users:
            return
        else:
            return users[0][0]
    
    def get_all_users_id(self) -> List[int]:
        users = list(map(lambda row: row[0], self.execute("""SELECT id FROM users""")))
        return users
    
    def get_stats(self, days: int) -> Dict[str, int]:
        res = {"new_users": 0, "active_users": 0, "set_love_cnt": 0, "back_love_cnt": 0}
        for user in self.execute("""SELECT * FROM users"""):
            last_set_love, registered, last_cmd, last_back_love = map(lambda x: None if x is None else dt.datetime.fromisoformat(x), user[3:7])
            if registered is not None and (dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - registered).days <= days:
                res["new_users"] += 1
            if last_cmd is not None and (dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - last_cmd).days <= days:
                res["active_users"] += 1
            if last_set_love is not None and (dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - last_set_love).days <= days:
                res["set_love_cnt"] += 1
            if last_back_love is not None and (dt.datetime.now(dt.timezone.utc).replace(tzinfo=None) - last_back_love).days <= days:
                res["back_love_cnt"] += 1
        res["back_love_cnt"] //= 2
        return res
    
    def add_suggestion(self, text: str, user_id: int) -> None:
        self.execute("""INSERT INTO suggestions (txt, user_id, dt)
                        VALUES (?, ?, CURRENT_TIMESTAMP)""", (text, user_id,))
    
    def set_was_messaged(self, user_id: int, value: bool) -> None:
        self.execute("""UPDATE users
                        SET was_messaged = ?
                        WHERE id = ?""", (value, user_id,))
    
    def get_was_messaged(self, user_id: int) -> bool | None:
        users = self.execute("""SELECT was_messaged FROM users
                                WHERE id = ?""", (user_id,))
        if not users:
            return
        else:
            return users[0][0]
    
    def reset_love(self, username: str) -> None:
        self.execute("""UPDATE users
                        SET love_usernames = '', last_set_love = NULL
                        WHERE username = ?""", (username,))


if __name__ == "__main__":
    db = DataBase("db.sqlite")
    db.execute("""INSERT INTO users (id, username)
                  VALUES (1, 'testuser')""")
    res = db.execute("""SELECT * FROM users""")
    for row in res:
        print(row)
