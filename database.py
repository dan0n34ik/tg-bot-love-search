import sqlite3
from typing import List, Any


class DataBase:
    def __init__(self, filename: str):
        self.filename = filename
        self.init_db()
    
    def init_db(self) -> None:
        con = sqlite3.connect(self.filename)
        cur = con.cursor()
        cur.execute("""CREATE TABLE IF NOT EXISTS users (
                            id INTEGER PRIMARY KEY,
                            username VARCHAR(64) UNIQUE NOT NULL,
                            love_usernames VARCHAR(512)
                       )""")
        con.commit()
        con.close()
    
    def execute(self, sql: str, parameters: sqlite3._Parameters = ()) -> List[Any]:
        con = sqlite3.connect(self.filename)
        cur = con.cursor()
        res = cur.execute(sql, parameters).fetchall()
        con.commit()
        con.close()
        return res

    def add_user(self, user_id: int, username: str):
        self.execute("""INSERT OR REPLACE INTO users (id, username)
                        VALUES (?, ?)""", (user_id, username))
    
    def set_love(self, user_id: int, love_usernames: str):
        self.execute("""UPDATE users
                        SET love_usernames = ?
                        WHERE id = ?""", (love_usernames, user_id))


if __name__ == "__main__":
    db = DataBase("db.sqlite")
    db.execute("""INSERT INTO users (id, username)
                  VALUES (1, 'testuser')""")
    res = db.execute("""SELECT * FROM users""")
    for row in res:
        print(row)
