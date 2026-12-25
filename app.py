import sqlite3
import sys
from pathlib import Path
from version import VERSION
from deepseek_api import create_blueprint

from flask import Flask, abort, jsonify, redirect, render_template, request, url_for

app = Flask(__name__)
DATA_DIR = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(app.root_path)
DB_PATH = str(DATA_DIR / "homework.db")
app.register_blueprint(create_blueprint(lambda: Path(DB_PATH).parent))


@app.context_processor
def release_context():
    return {"release_version": VERSION}


def connect_db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def find_class(connection, class_id):
    return connection.execute(
        "SELECT id, name FROM classes WHERE id = ?",
        (class_id,),
    ).fetchone()


def parse_homework_payload(data):
    if not isinstance(data, dict):
        return None, "请求体必须是 JSON 对象"

    content = data.get("content")
    if not isinstance(content, str) or not content.strip():
        return None, "content 不能为空"
    content = content.strip()

    subject = data.get("subject")
    if not isinstance(subject, str) or not subject.strip():
        return None, "subject 不能为空"
    subject = subject.strip()

    homework_date = data.get("homework_date")
    if not isinstance(homework_date, str) or not homework_date.strip():
        return None, "homework_date 不能为空"
    homework_date = homework_date.strip()

    note = data.get("note", "")
    if not isinstance(note, str):
        return None, "note 必须是字符串"

    return {
        "content": content,
        "subject": subject,
        "homework_date": homework_date,
        "note": note,
    }, None


@app.route("/")
def index():
    connection = connect_db()
    try:
        first_class = connection.execute(
            "SELECT id FROM classes ORDER BY id LIMIT 1"
        ).fetchone()
    finally:
        connection.close()

    if first_class is None:
        abort(404, description="暂无班级")
    return redirect(url_for("class_page", class_id=first_class["id"]))


@app.route("/class/<int:class_id>")
def class_page(class_id):
    connection = connect_db()
    try:
        class_row = find_class(connection, class_id)
        if class_row is None:
            abort(404, description="班级不存在")
        class_info = dict(class_row)
    finally:
        connection.close()

    return render_template("class.html", class_info=class_info)


@app.route("/eecobot")
def eecobot():
    return render_template("eecobot.html")


@app.route("/api/classes/<int:class_id>/homeworks")
def get_class_homeworks(class_id):
    connection = connect_db()
    try:
        if find_class(connection, class_id) is None:
            return jsonify({"error": "班级不存在"}), 404

        rows = connection.execute(
            """
            SELECT id, class_id, content, subject, homework_date, note
            FROM homeworks
            WHERE class_id = ?
            ORDER BY id
            """,
            (class_id,),
        ).fetchall()
        items = [dict(row) for row in rows]
    finally:
        connection.close()

    return jsonify({"items": items})


@app.route("/api/classes/<int:class_id>/homeworks", methods=["POST"])
def create_homework(class_id):
    data = request.get_json(silent=True)
    values, error = parse_homework_payload(data)

    if error:
        return jsonify({"error": error}), 400

    connection = connect_db()
    try:
        if find_class(connection, class_id) is None:
            return jsonify({"error": "班级不存在"}), 404

        with connection:
            cursor = connection.execute(
                """
                INSERT INTO homeworks
                    (class_id, content, subject, homework_date, note)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    class_id,
                    values["content"],
                    values["subject"],
                    values["homework_date"],
                    values["note"],
                ),
            )
            homework_id = cursor.lastrowid
    finally:
        connection.close()

    return jsonify({"id": homework_id}), 201


@app.route(
    "/api/classes/<int:class_id>/homeworks/<int:homework_id>",
    methods=["PUT"],
)
def update_homework(class_id, homework_id):
    data = request.get_json(silent=True)
    values, error = parse_homework_payload(data)

    if error:
        return jsonify({"error": error}), 400

    connection = connect_db()
    try:
        if find_class(connection, class_id) is None:
            return jsonify({"error": "班级不存在"}), 404

        existing = connection.execute(
            "SELECT id FROM homeworks WHERE id = ? AND class_id = ?",
            (homework_id, class_id),
        ).fetchone()
        if existing is None:
            return jsonify({"error": "作业不存在或不属于该班级"}), 404

        with connection:
            connection.execute(
                """
                UPDATE homeworks
                SET content = ?, subject = ?, homework_date = ?, note = ?
                WHERE id = ? AND class_id = ?
                """,
                (
                    values["content"],
                    values["subject"],
                    values["homework_date"],
                    values["note"],
                    homework_id,
                    class_id,
                ),
            )
    finally:
        connection.close()

    return jsonify({"id": homework_id}), 200


@app.route(
    "/api/classes/<int:class_id>/homeworks/<int:homework_id>",
    methods=["DELETE"],
)
def delete_homework(class_id, homework_id):
    connection = connect_db()
    try:
        with connection:
            cursor = connection.execute(
                "DELETE FROM homeworks WHERE id = ? AND class_id = ?",
                (homework_id, class_id),
            )
            deleted = cursor.rowcount

        if deleted == 0:
            return jsonify({"error": "作业不存在或不属于该班级"}), 404
    finally:
        connection.close()

    return "", 204
