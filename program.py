
import glob
import json
import os
import re
import shutil
import traceback
from unicodedata import category

from scripts import qp_file_reader, files_helper, ms_file_reader, q_id_helper as q_h, validations, db_helper, \
    ms_db_helper, qp_db_helper, category_db_helper

# files_pattern = "./past_exams/*_P*/*"
files_pattern = "./data/past_exams/4024_P*/*"
# files_pattern = "./data/past_exams/4024_P1/*_24*_*"
# files_pattern = "./data/past_exams/4024_P1/*_24w_2*"

paper_files = glob.glob( files_pattern + "qp.pdf")
ms_files = glob.glob( files_pattern + "ms.pdf")

print("There are {} paper files ".format(len(paper_files)))
print("There are {} mark scheme files \n".format(len(ms_files)))

exams_list = files_helper.pair_paper_and_ms_files(paper_files, ms_files)
exams_list = sorted(exams_list, key=lambda exam_list: exam_list[0], reverse=True)
print("There are {} exams".format(len(exams_list)))


# category_db_helper.create_exam_questions_table()
# db_helper.create_ms_tables()
# ms_exam_info = ms_file_reader.get_exam_mark_scheme_info(exam[1])
# ms_file_reader.save_exam_to_db(ms_exam_info)

# def initialize_db():
#     db_helper.create_bbox_table()
#     ms_db_helper.create_ms_tables()
#     qp_db_helper.create_db_tables()

# def clear_db():
#     db_helper.clear_bbox_table()
#     ms_db_helper.clear_ms_tables()
#     qp_db_helper.clear_qp_tables()

# exams_folder_path= "./data/exam_images"
# for exam in exams_list:
#     try:
#         exam_id = q_h.get_exam_id_from_file_name(exam[0])
#         exam_folder_path = os.path.join(exams_folder_path, exam_id)
#         if os.path.exists(exam_folder_path):
#             shutil.rmtree(exam_folder_path)
#         os.makedirs(exam_folder_path, exist_ok=True)
#         shutil.copy(exam[0], exam_folder_path)
#         shutil.copy(exam[1], exam_folder_path)
#
#         questions_list = db_helper.get_valid_exam_questions(exam_id)
#         ms_file_reader.export_exam_to_images(exam_id, questions_list, exam[1], exam_folder_path)
#         qp_file_reader.export_exam_to_images(exam_id, questions_list, exam[0], exam_folder_path)
#     except Exception as e:
#         print(e)
#         traceback.print_exc()

# exams_folder_path= "./data/exam_images"
# json_data = []
# for exam in exams_list:
#     try:
#         exam_id = q_h.get_exam_id_from_file_name(exam[0])
#         exam_folder_path = os.path.join(exams_folder_path, exam_id)
#
#         questions_list = db_helper.get_valid_exam_questions(exam_id)
#         result = qp_file_reader.extract_exam_questions_text(exam_id, questions_list, exam[0], exam_folder_path)
#         for r in result:
#             json_data.append({"id1": r[0], "id2": r[1], "question": r[2]})
#     except Exception as e:
#         print(e)
#         traceback.print_exc()
#
# with open("mydata.json", "w") as final:
#     json.dump(json_data, final)


ai_categories_file= "./data/ai_categories.json"

with open(ai_categories_file, 'r') as data_file:
    json_data = data_file.read()
    data = json.loads(json_data)

    for row in data:
        category_db_helper.update_ai_categories_info(row["exam_id"], row["q_no"], row["calude_cat"], row["chatgpt_cat"],row["gemini_cat"])

# for paper_file in paper_files:
#     try:
#         exam_id = q_h.get_exam_id_from_file_name(paper_file)
#         ms_exam_info = ms_db_helper.get_ms_exam_info(exam_id)
#         paper_info = qp_file_reader.get_exam_paper_info(paper_file, ms_exam_info)
#         qp_file_reader.save_exam_to_db(paper_info)
#     except Exception as e:
#         print(paper_file, e)
#         traceback.print_exc()

#
# for ms_file in ms_files:
#     try:
#         exam_id = q_h.get_exam_id_from_file_name(ms_file)
#         ms_exam_info = ms_file_reader.get_exam_mark_scheme_info(ms_file)
#         ms_file_reader.save_exam_to_db(ms_exam_info)
#     except Exception as e:
#         print(ms_file, e)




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


