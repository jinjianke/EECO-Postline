import os
import sqlite3

from flask import Flask, jsonify, render_template, request

app = Flask(__name__)
def connect_db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection
DB_PATH = os.path.join(app.root_path, "homework.db")

@app.route("/teacher")
def teacher_page():
    connection = connect_db()
    try:
        teachers = [
            dict(row)
            for row in connection.execute(
                "SELECT id, name FROM teachers ORDER BY id"
            ).fetchall()
        ]
        classes = [
            dict(row)
            for row in connection.execute(
                "SELECT id, name FROM classes ORDER BY id"
            ).fetchall()
        ]
    finally:
        connection.close()

    return render_template("teacher.html", teachers=teachers, classes=classes)


@app.route("/api/homeworks")
def get_homeworks():
    class_id = request.args.get("class_id", type=int)
    date = request.args.get("date")

    if class_id is None or not date:
        return jsonify({"error": "请提供班级编号和日期"}), 400

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    try:
        rows = connection.execute(
            """
            SELECT h.id, h.content, h.subject, h.homework_date, h.teacher_id, h.note
            FROM homeworks h
            JOIN homework_classes hc ON hc.homework_id = h.id
            WHERE hc.class_id = ? AND h.homework_date = ?
            ORDER BY h.id
            """,
            (class_id, date),
        ).fetchall()
        items = [dict(row) for row in rows]
    finally:
        connection.close()

    return jsonify({"items": items})

@app.route("/api/homeworks", methods=["POST"])
def create_homework():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "请求体必须是 JSON 对象"}), 400

    content = data.get("content")
    if not isinstance(content, str) or not content.strip():
        return jsonify({"error": "content 不能为空"}), 400
    content = content.strip()

    subject = data.get("subject")
    if not isinstance(subject, str) or not subject.strip():
        return jsonify({"error": "subject 不能为空"}), 400
    subject = subject.strip()

    homework_date = data.get("homework_date")
    if not isinstance(homework_date, str) or not homework_date.strip():
        return jsonify({"error": "homework_date 不能为空"}), 400
    homework_date = homework_date.strip()

    note = data.get("note", "")
    if not isinstance(note, str):
        return jsonify({"error": "note 必须是字符串"}), 400

    teacher_id = data.get("teacher_id")
    if not isinstance(teacher_id, int) or isinstance(teacher_id, bool):
        return jsonify({"error": "teacher_id 必须是整数"}), 400

    class_ids = data.get("class_ids")
    if not isinstance(class_ids, list) or not class_ids:
        return jsonify({"error": "class_ids 必须是非空数组"}), 400

    if any(
        not isinstance(class_id, int) or isinstance(class_id, bool)
        for class_id in class_ids
    ):
        return jsonify({"error": "class_ids 中的每一项都必须是整数"}), 400

    if len(set(class_ids)) != len(class_ids):
        return jsonify({"error": "class_ids 不能包含重复的班级编号"}), 400

    connection = connect_db()
    try:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO homeworks (content, subject, homework_date, teacher_id, note)
                VALUES (?, ?, ?, ?, ?)
                """,
                (content, subject, homework_date, teacher_id, note),
            )
            homework_id = cursor.lastrowid

            connection.executemany(
                "INSERT INTO homework_classes (homework_id, class_id) VALUES (?, ?)",
                [(homework_id, class_id) for class_id in class_ids],
            )
    except sqlite3.IntegrityError:
        return jsonify({"error": "老师或班级不存在，或关联数据有问题"}), 400
    finally:
        connection.close()

    return jsonify({"id": homework_id}), 201





@app.route("/")
def index():
    return render_template("index.html")