import sqlite3

connection = sqlite3.connect("homework.db")
cursor = connection.cursor()
cursor.execute("PRAGMA foreign_keys = ON")

# ---------- 建表 ----------
cursor.execute("""
CREATE TABLE classes (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
)
""")

cursor.execute("""
CREATE TABLE homeworks (
    id INTEGER PRIMARY KEY,
    class_id INTEGER NOT NULL,
    content TEXT NOT NULL,
    subject TEXT NOT NULL,
    homework_date TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE CASCADE
)
""")

# ---------- 测试数据 ----------
cursor.execute("INSERT INTO classes (id, name) VALUES (?, ?)", (1, "班级1"))
cursor.execute("INSERT INTO classes (id, name) VALUES (?, ?)", (2, "班级2"))

cursor.execute("""
INSERT INTO homeworks (id, class_id, content, subject, homework_date, note)
VALUES (?, ?, ?, ?, ?, ?)
""", (1, 1, "完成课本第85页第1～5题", "数学", "2026-12-18", "写出解题过程"))

cursor.execute("""
INSERT INTO homeworks (id, class_id, content, subject, homework_date, note)
VALUES (?, ?, ?, ?, ?, ?)
""", (2, 2, "背诵第一单元单词", "英语", "2026-12-18", ""))

connection.commit()

# ---------- 查询验证 ----------
cursor.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")
print("数据表：", cursor.fetchall())

cursor.execute("SELECT id, name FROM classes ORDER BY id")
print("班级：", cursor.fetchall())

cursor.execute(
    "SELECT id, class_id, subject, content, homework_date, note "
    "FROM homeworks ORDER BY id"
)
print("作业：", cursor.fetchall())

cursor.execute("""
SELECT id, subject, content
FROM homeworks
WHERE class_id = ? AND homework_date = ?
ORDER BY id
""", (1, "2026-12-18"))
print("班级 1 @ 2026-12-18：", cursor.fetchall())

cursor.execute("""
SELECT id, subject, content
FROM homeworks
WHERE class_id = ? AND homework_date = ?
ORDER BY id
""", (2, "2026-12-18"))
print("班级 2 @ 2026-12-18：", cursor.fetchall())

cursor.execute("PRAGMA foreign_key_list(homeworks)")
print("homeworks 外键：", cursor.fetchall())

connection.close()
