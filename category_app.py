import glob
import os

from flask import Flask, jsonify, request

from scripts import category_db_helper

app = Flask(__name__)
question_folder_path_pattern = "./data/exam_questions/{}/{}/*_qp.png"

@app.route("/next_10_questions", methods=["GET", "POST"])
def next_10_question():
    list = category_db_helper.get_next_n_questions("4024", 10)
    return jsonify(list)

@app.route("/get_question_images/<exam_id>/<int:q_no>", methods=["GET", "POST"])
def get_question_images(exam_id, q_no):
    question_folder_path = question_folder_path_pattern.format(exam_id, q_no)
    image_files = glob.glob( question_folder_path)
    abs_image_paths = []
    for image_file in image_files:
        abs_image_paths.append(os.path.realpath(image_file))
    return jsonify(sorted( abs_image_paths))

def hello():
    return jsonify(message="Hello!")

if __name__ == "__main__":
    app.run(debug=True)