"""创建数据库及导入默认作业。重复导入不会添加相同记录。"""
import sqlite3
from pathlib import Path

from default_homeworks import HOMEWORKS


def initialize_database(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS classes (
                id INTEGER PRIMARY KEY, name TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS homeworks (
                id INTEGER PRIMARY KEY,
                class_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                subject TEXT NOT NULL,
                homework_date TEXT NOT NULL,
                note TEXT NOT NULL DEFAULT '',
                FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE CASCADE
            );
        """)
        connection.execute("INSERT OR IGNORE INTO classes (id, name) VALUES (1, '班级1')")
        added = 0
        for date, subject, content, note in HOMEWORKS:
            added += connection.execute("""
                INSERT INTO homeworks (class_id, content, subject, homework_date, note)
                SELECT 1, ?, ?, ?, ?
                WHERE NOT EXISTS (
                    SELECT 1 FROM homeworks
                    WHERE class_id = 1 AND content = ? AND subject = ?
                    AND homework_date = ? AND note = ?
                )
            """, (content, subject, date, note, content, subject, date, note)).rowcount
    return added


if __name__ == "__main__":
    target = Path(__file__).resolve().parent / "homework.db"
    print(f"导入 {initialize_database(target)} 条作业：{target}")
