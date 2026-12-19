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

cursor.execute("""
CREATE TABLE homework_classes (
    homework_id INTEGER NOT NULL,
    class_id INTEGER NOT NULL,
    PRIMARY KEY (homework_id, class_id),
    FOREIGN KEY (homework_id) REFERENCES homeworks(id) ON DELETE CASCADE,
    FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE CASCADE
)
""")

# ---------- 测试数据 ----------
cursor.execute("INSERT INTO classes (id, name) VALUES (?, ?)", (1, "班级1"))
cursor.execute("INSERT INTO classes (id, name) VALUES (?, ?)", (2, "班级2"))

cursor.execute("INSERT INTO teachers (id, name) VALUES (?, ?)", (1, "张老师"))
cursor.execute("INSERT INTO teachers (id, name) VALUES (?, ?)", (2, "李老师"))

cursor.execute("""
INSERT INTO homeworks (id, content, subject, homework_date, teacher_id, note)
VALUES (?, ?, ?, ?, ?, ?)
""", (1, "完成课本第85页第1～5题", "数学", "2026-12-18", 1, "写出解题过程"))

cursor.execute("""
INSERT INTO homeworks (id, content, subject, homework_date, teacher_id, note)
VALUES (?, ?, ?, ?, ?, ?)
""", (2, "背诵第一单元单词", "英语", "2026-12-18", 2, ""))

# 数学作业：班级 1、班级 2；英语作业：班级 2
cursor.execute("INSERT INTO homework_classes (homework_id, class_id) VALUES (?, ?)", (1, 1))
cursor.execute("INSERT INTO homework_classes (homework_id, class_id) VALUES (?, ?)", (1, 2))
cursor.execute("INSERT INTO homework_classes (homework_id, class_id) VALUES (?, ?)", (2, 2))

connection.commit()

# ---------- 查询验证 ----------
cursor.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")
print("数据表：", cursor.fetchall())

cursor.execute("""
SELECT hc.homework_id, c.name
FROM homework_classes hc
JOIN classes c ON c.id = hc.class_id
ORDER BY hc.homework_id, hc.class_id
""")
print("作业与班级关联：", cursor.fetchall())

cursor.execute("""
SELECT h.id, h.subject, h.content
FROM homeworks h
JOIN homework_classes hc ON hc.homework_id = h.id
WHERE hc.class_id = ? AND h.homework_date = ?
ORDER BY h.id
""", (1, "2026-12-18"))
print("班级 1 @ 2026-12-18：", cursor.fetchall())

cursor.execute("""
SELECT h.id, h.subject, h.content
FROM homeworks h
JOIN homework_classes hc ON hc.homework_id = h.id
WHERE hc.class_id = ? AND h.homework_date = ?
ORDER BY h.id
""", (2, "2026-12-18"))
print("班级 2 @ 2026-12-18：", cursor.fetchall())

cursor.execute("PRAGMA foreign_key_list(homework_classes)")
print("homework_classes 外键：", cursor.fetchall())

connection.close()
