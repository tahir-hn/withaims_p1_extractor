import glob
import os
from http.client import HTTPException

from flask import Flask, jsonify, request
from flask_cors import CORS
from pydantic import BaseModel
from scripts import category_db_helper, mock_exam_db_helper

from datetime import date, time
from flask import Flask, jsonify, request

from scripts.mock_exam_db_helper import *

app = Flask(__name__)
CORS(app, origins=["http://localhost:5173", "http://127.0.0.1:5173"])

question_folder_path_pattern = "./data/exam_questions/{}/{}/*_qp.png"


# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────
def exam_to_dict(exam) -> dict:
    return {
        "id":               exam.id,
        "exam_date":        str(exam.exam_date),
        "start_time":       str(exam.start_time),
        "paper_name":       exam.paper_name,
        "duration_minutes": exam.duration_minutes,
        "total_marks":      exam.total_marks,
        "instructions":     exam.instructions,
        "closed":           exam.closed,
        "questions":        [question_to_dict(q) for q in exam.questions],
    }


def question_to_dict(q) -> dict:
    return {
        "mock_exam_id":   q.mock_exam_id,
        "past_exam_id":   q.past_exam_id,
        "past_q_no":      q.past_q_no,
        "mock_exam_q_no": q.mock_exam_q_no,
        "images":         get_question_images( q.past_exam_id, q.past_q_no),
    }


# ─────────────────────────────────────────────
# Mock Exam routes
# ─────────────────────────────────────────────
@app.post("/mock-exams")
def add_mock_exam():
    """Create a new mock exam."""
    body = request.get_json()
    try:
        exam = crud_add_mock_exam(
            exam_date=date.fromisoformat(body["exam_date"]),
            start_time=time.fromisoformat(body["start_time"]),
            paper_name=body["paper_name"],
            duration_minutes=int(body["duration_minutes"]),
            total_marks=int(body["total_marks"]),
            instructions=body.get("instructions"),
        )
        return jsonify(exam_to_dict(exam)), 201
    except (KeyError, ValueError) as e:
        return jsonify({"error": str(e)}), 400


@app.delete("/mock-exams/<int:exam_id>")
def remove_mock_exam(exam_id: int):
    """Delete a mock exam and all its questions."""
    if not crud_remove_mock_exam(exam_id):
        return jsonify({"error": "Mock exam not found"}), 404
    return jsonify({"detail": f"Mock exam {exam_id} deleted"}), 200


@app.get("/mock-exams")
def get_all_mock_exams():
    """Return all mock exams with their questions."""
    exams = crud_get_all_mock_exams()
    return jsonify([exam_to_dict(e) for e in exams]), 200


@app.get("/mock-exams/<int:exam_id>")
def get_mock_exam(exam_id: int):
    """Return a single mock exam with its questions."""
    exam = crud_get_mock_exam(exam_id)
    if exam is None:
        return jsonify({"error": "Mock exam not found"}), 404
    return jsonify(exam_to_dict(exam)), 200

@app.post("/close-mock-exam/<int:exam_id>")
def close_mock_exam(exam_id: int):
    """Return a single mock exam with its questions."""
    exam = crud_close_mock_exam(exam_id)
    if exam is None:
        return jsonify({"error": "Mock exam not found"}), 404
    return jsonify(exam_to_dict(exam)), 200


# ─────────────────────────────────────────────
# Mock Exam Question routes
# ─────────────────────────────────────────────
@app.post("/mock-exams/<int:exam_id>/questions")
def add_question_to_mock_exam(exam_id: int):
    """Add a question from a past exam to a mock exam."""
    if crud_get_mock_exam(exam_id) is None:
        return jsonify({"error": "Mock exam not found"}), 404
    body = request.get_json()
    try:
        q = crud_add_question_to_mock_exam(
            mock_exam_id=exam_id,
            past_exam_id=int(body["past_exam_id"]),
            past_q_no=int(body["past_q_no"]),
            mock_exam_q_no=int(body["mock_exam_q_no"]),
        )
        return jsonify(question_to_dict(q)), 201
    except (KeyError, ValueError) as e:
        return jsonify({"error": str(e)}), 400


@app.delete("/mock-exams/<int:exam_id>/questions")
def remove_question_from_mock_exam(exam_id: int):
    """Remove a specific question. Pass past_exam_id & past_q_no as query params."""
    try:
        past_exam_id = int(request.args["past_exam_id"])
        past_q_no    = int(request.args["past_q_no"])
    except (KeyError, ValueError):
        return jsonify({"error": "past_exam_id and past_q_no are required query params"}), 400

    if not crud_remove_question_from_mock_exam(exam_id, past_exam_id, past_q_no):
        return jsonify({"error": "Question not found"}), 404
    return jsonify({"detail": "Question removed"}), 200


@app.patch("/mock-exams/<int:exam_id>/questions")
def change_mock_question_no(exam_id: int):
    """Change the mock_exam_q_no of an existing question."""
    body = request.get_json()
    try:
        q = crud_change_mock_question_no(
            mock_exam_id=exam_id,
            past_exam_id=int(body["past_exam_id"]),
            past_q_no=int(body["past_q_no"]),
            new_mock_exam_q_no=int(body["new_mock_exam_q_no"]),
        )
    except (KeyError, ValueError) as e:
        return jsonify({"error": str(e)}), 400

    if q is None:
        return jsonify({"error": "Question not found"}), 404
    return jsonify(question_to_dict(q)), 200


@app.route("/next_10_questions/<exam_code>/<int:category>", methods=["GET", "POST"])
def next_10_question(exam_code, category):
    # ALL_MATCH = 0, CLAUDE_CHATGPT = 1, CLAUDE_GEMINI = 2, CHATGPT_GEMINI = 3, NON_MATCH = 4
    results = category_db_helper.get_next_n_questions(exam_code, category, 250)

    for result in results:
        result["images"] = get_question_images( result["exam_id"], result["q_no"])
    return jsonify(results)

@app.route("/get_question_images/<exam_id>/<int:q_no>", methods=["GET", "POST"])
def get_question_images(exam_id, q_no):
    question_folder_path = question_folder_path_pattern.format(exam_id, q_no)
    image_files = glob.glob( question_folder_path)
    # abs_image_paths = []
    # for image_file in image_files:
    #     abs_image_paths.append(os.path.realpath(image_file))
    return sorted(image_files)
    # return jsonify(sorted( abs_image_paths))

@app.route("/update_question_category/<exam_id>/<int:q_no>/<int:category>", methods=["POST"])
def update_question_category(exam_id, q_no, category):
    row_count = category_db_helper.update_question_category(exam_id, q_no, category)
    return jsonify(row_count > 0)


def hello():
    return jsonify(message="Hello!")

if __name__ == "__main__":
    app.run(debug=True)