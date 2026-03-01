import glob
import os

from flask import Flask, jsonify, request
from flask_cors import CORS

from scripts import category_db_helper

app = Flask(__name__)
CORS(app, origins=["http://localhost:5173", "http://127.0.0.1:5173"])


question_folder_path_pattern = "./data/exam_questions/{}/{}/*_qp.png"

@app.route("/next_10_questions/<exam_code>/<int:ai_category>", methods=["GET", "POST"])
def next_10_question(exam_code, ai_category):
    # ALL_MATCH = 0, CLAUDE_CHATGPT = 1, CLAUDE_GEMINI = 2, CHATGPT_GEMINI = 3, NON_MATCH = 4
    results = category_db_helper.get_next_n_questions(exam_code, ai_category, 100)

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
    return sorted( image_files)
    # return jsonify(sorted( abs_image_paths))

@app.route("/update_question_category/<exam_id>/<int:q_no>/<int:category>", methods=["POST"])
def update_question_category(exam_id, q_no, category):
    row_count = category_db_helper.update_question_category(exam_id, q_no, category)
    return jsonify(row_count > 0)

def hello():
    return jsonify(message="Hello!")

if __name__ == "__main__":
    app.run(debug=True)