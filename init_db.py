import sqlite3

# 1. 连接数据库；homework.db 不存在时会自动创建
connection = sqlite3.connect("homework.db")
cursor = connection.cursor()
cursor.execute("PRAGMA foreign_keys = ON")





cursor.execute("""
CREATE TABLE classes (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL)""")
cursor.execute("""
CREATE TABLE teachers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
)
""")
cursor.execute("""
CREATE TABLE homeworks (
    id INTEGER PRIMARY KEY,
    content TEXT NOT NULL,
    subject TEXT NOT NULL,
    homework_date TEXT NOT NULL,
    teacher_id INTEGER NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (teacher_id) REFERENCES teachers(id)
)
""")
cursor.execute(
    "INSERT INTO classes (id, name) VALUES (?, ?)",
    (1, "班级1")
)
cursor.execute(
    "INSERT INTO classes (id, name) VALUES (?, ?)",
    (2, "班级2")
)

cursor.execute(
    "INSERT INTO teachers (id, name) VALUES (?, ?)",
    (1, "张老师")
)
cursor.execute(
    "INSERT INTO teachers (id, name) VALUES (?, ?)",
    (2, "李老师")
)

cursor.execute("""
INSERT INTO homeworks (id, content, subject, homework_date, teacher_id, note)
VALUES (?, ?, ?, ?, ?, ?)
""", (1, "完成课本第85页第1～5题", "数学", "2026-12-18", 1, "写出解题过程"))

cursor.execute("""
INSERT INTO homeworks (id, content, subject, homework_date, teacher_id, note)
VALUES (?, ?, ?, ?, ?, ?)
""", (2, "背诵第一单元单词", "英语", "2026-12-18", 2, ""))

connection.commit()

# ---------- 查询验证 ----------
cursor.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")
print("数据表：", cursor.fetchall())

cursor.execute("SELECT id, name FROM classes ORDER BY id")
print("班级：", cursor.fetchall())

cursor.execute("SELECT id, name FROM teachers ORDER BY id")
print("老师：", cursor.fetchall())

cursor.execute("""
SELECT h.id, h.subject, h.content, t.name
FROM homeworks h
JOIN teachers t ON t.id = h.teacher_id
ORDER BY h.id
""")
print("作业和老师：", cursor.fetchall())

cursor.execute("PRAGMA foreign_key_list(homeworks)")
print("homeworks 外键：", cursor.fetchall())

connection.close()






"""connection = sqlite3.connect("homework.db")
cursor = connection.cursor()
cursor.execute("PRAGMA foreign_keys = ON")

# 1. 建表：classes、teachers、homeworks

# 2. 插入测试数据：先 classes、teachers，再 homeworks

connection.commit()

# 3. 查询验证

connection.close()   给我一些写的思路"""