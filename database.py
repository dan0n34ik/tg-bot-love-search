import sqlite3
import datetime as dt
from typing import List, Any, Dict


class DataBase:
    def __init__(self, filename: str):
        self.filename = filename
        self.init_db()
    
    def execute(self, sql: str, parameters = ()) -> List[Any]:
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
                            last_set_love DATETIME
                       )""")

    def add_user(self, user_id: int, username: str) -> None:
        self.execute("""INSERT OR REPLACE INTO users (id, username)
                        VALUES (?, ?)""", (user_id, username))
    
    def set_love(self, user_id: int, love_usernames: str) -> None:
        self.execute("""UPDATE users
                        SET love_usernames = ?, last_set_love = CURRENT_TIMESTAMP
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
    
    def get_all_users(self) -> List[int]:
        users = list(map(lambda row: row[0], self.execute("""SELECT id FROM users""")))
        return users


if __name__ == "__main__":
    db = DataBase("db.sqlite")
    db.execute("""INSERT INTO users (id, username)
                  VALUES (1, 'testuser')""")
    res = db.execute("""SELECT * FROM users""")
    for row in res:
        print(row)
