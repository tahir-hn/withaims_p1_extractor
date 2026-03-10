import glob
import json
import os
import re
import shutil
import traceback
from unicodedata import category

from scripts import qp_file_reader, files_helper, ms_file_reader, q_id_helper as q_h, validations, db_helper, \
    ms_db_helper, qp_db_helper, category_db_helper, mock_exam_helper


def export_exam_images(exams_list):
    exams_folder_path = "./data/exam_images"
    for exam in exams_list:
        try:
            exam_id = q_h.get_exam_id_from_file_name(exam[0])
            exam_folder_path = os.path.join(exams_folder_path, exam_id)
            if os.path.exists(exam_folder_path):
                shutil.rmtree(exam_folder_path)
            os.makedirs(exam_folder_path, exist_ok=True)
            shutil.copy(exam[0], exam_folder_path)
            shutil.copy(exam[1], exam_folder_path)

            questions_list = db_helper.get_valid_exam_questions(exam_id)
            ms_file_reader.export_exam_to_images(exam_id, questions_list, exam[1], exam_folder_path)
            qp_file_reader.export_exam_to_images(exam_id, questions_list, exam[0], exam_folder_path)
        except Exception as e:
            print(e)
            traceback.print_exc()

def initialize_db():
    db_helper.create_bbox_table()
    ms_db_helper.create_ms_tables()
    qp_db_helper.create_db_tables()

def clear_db():
    db_helper.clear_bbox_table()
    ms_db_helper.clear_ms_tables()
    qp_db_helper.clear_qp_tables()


def extract_exam_texts(exams_list):
    global exam_id, questions_list
    exams_folder_path = "./data/exam_images"
    json_data = []
    for exam in exams_list:
        try:
            exam_id = q_h.get_exam_id_from_file_name(exam[0])
            exam_folder_path = os.path.join(exams_folder_path, exam_id)

            questions_list = db_helper.get_valid_exam_questions(exam_id)
            result = qp_file_reader.extract_exam_questions_text(exam_id, questions_list, exam[0], exam_folder_path)
            if( result != None):
                for r in result:
                    json_data.append({"id1": r[0], "id2": r[1], "question": r[2]})
            else:
                print(exam_id, exam[0], questions_list)
        except Exception as e:
            print(e)
            traceback.print_exc()

    with open("mydata.json", "w") as final:
        json.dump(json_data, final)


def update_ai_categories():
    ai_categories_file = "./data/physics_categories.json"

    with open(ai_categories_file, 'r') as data_file:
        json_data = data_file.read()
        data = json.loads(json_data)

        for row in data:
            category_db_helper.update_question_category(row["exam_id"], row["q_no"], row["category"])


def extract_paper_info(paper_files):
    paper_file = None
    try:
        for paper_file in paper_files:
            exam_id = q_h.get_exam_id_from_file_name(paper_file)
            ms_exam_info = ms_db_helper.get_ms_exam_info(exam_id)
            paper_info = qp_file_reader.get_exam_paper_info(paper_file, ms_exam_info)
            qp_file_reader.save_exam_to_db(paper_info)
    except Exception as e:
        print(paper_file, e)
        traceback.print_exc()


def extract_ms_info(ms_files):
    for ms_file in ms_files:
        try:
            exam_id = q_h.get_exam_id_from_file_name(ms_file)
            ms_exam_info = ms_file_reader.get_exam_mark_scheme_info(ms_file)
            ms_file_reader.save_exam_to_db(ms_exam_info)
        except Exception as e:
            print(ms_file, e)
            traceback.print_exc()


def generate_mock_exam_files(ids):
    export_path = "./data/papers/"
    for mock_exam_id in ids:
        mock_exam_helper.generate_mock_exam(mock_exam_id, export_path + "{}_qp.pdf".format(mock_exam_id))
        mock_exam_helper.generate_mock_exam_solution(mock_exam_id, export_path + "{}_ms.pdf".format(mock_exam_id))

        # bad_occurred = False
        # for p_q in paper_info.questions_list:
        #     ms_q = [ q for q in ms_exam_info.questions_list if q.q_no == p_q.q_no]
        #     ms_q = ms_q[0]
        #
        #     for sub_q in p_q.sub_questions:
        #         ms_item = [ i for i in ms_q.sub_questions if i.q_id == sub_q.q_id]
        #         if len(ms_item) > 0 and ms_item[0].marks == sub_q.marks:
        #             good_sub_questions += 1
        #         else:
        #             bad_sub_questions += 1
        #             bad_occurred = True
        #
        #     if bad_occurred:
        #         bad_questions += 1
        #     else:
        #         good_questions += 1
        # if paper_info.maximum_marks != paper_info.total_marks:
        #     print(exam_id, [x.total_marks for x in paper_info.questions_list])
        # else:
        #     print( exam_id, paper_info.maximum_marks, paper_info.total_marks)

        # print(exam_id, len(ms_exam_info.questions_list), len(paper_info.questions_list) , len(ms_exam_info.questions_list) == len(paper_info.questions_list))
        # for q in paper_info.questions_list:
        #     for sub_q in q.sub_questions:
        #         print("\t", q_h.to_printable_question_no(sub_q.q_id), sub_q.marks)


