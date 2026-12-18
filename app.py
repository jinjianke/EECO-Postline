from flask import Flask, request, jsonify, render_template


homeworks = [
    {
        "id": 1,
        "content": "完成课本第85页第1～5题",
        "subject": "数学",
        "homework_date": "2026-12-18",
        "teacher_id": 1,
        "note": "写出解题过程",
        "class_ids": [1, 2]
    },
    {
        "id": 2,
        "content": "背诵第一单元单词",
        "subject": "英语",
        "homework_date": "2026-12-18",
        "teacher_id": 2,
        "note": "",
        "class_ids": [2]
    }
]

app = Flask(__name__)
@app.route("/api/homeworks")
def get_homeworks():
    class_id = request.args.get("class_id", type=int)
    date = request.args.get("date")

    if class_id is None or not date:
        return jsonify({"error": "请提供班级编号和日期"}), 400

    results = []

    for homework in homeworks:
        # 在这里补充筛选逻辑
        if class_id in homework["class_ids"] and date==homework["homework_date"]:
            results.append(homework)

    return jsonify({"items": results})


@app.route("/")
def index():
    return render_template("index.html")#"D:\Project\EECO-Postline\homework-board\templates\index.html"