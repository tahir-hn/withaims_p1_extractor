
import glob
import json
import os
import re
import shutil
import traceback
from unicodedata import category

import util.utils
from scripts import qp_file_reader, files_helper, ms_file_reader, q_id_helper as q_h, validations, db_helper, \
    ms_db_helper, qp_db_helper, category_db_helper, mock_exam_db_helper, mock_exam_helper

# files_pattern = "./past_exams/*_P*/*"
# files_pattern = "./data/past_exams/5054_P1/*"
# files_pattern = "./data/past_exams/4024_P1/*_24*_*"
files_pattern = "./data/past_exams/5054_P1/*_25s_1_"

paper_files = glob.glob( files_pattern + "qp.pdf")
ms_files = glob.glob( files_pattern + "ms.pdf")

print("There are {} paper files ".format(len(paper_files)))
print("There are {} mark scheme files \n".format(len(ms_files)))

exams_list = files_helper.pair_paper_and_ms_files(paper_files, ms_files)
exams_list = sorted(exams_list, key=lambda exam_list: exam_list[0], reverse=True)
print("There are {} exams".format(len(exams_list)))

# paper_files.remove("./data/past_exams/5054_P2/5054_P2_17w_1_qp.pdf")
# paper_files = ["./data/past_exams/4024_P2/4024_P2_21w_2_qp.pdf"]
# util.utils.extract_ms_info(ms_files)
# util.utils.extract_paper_info(paper_files)
# util.utils.extract_exam_texts(exams_list)
# util.utils.update_ai_categories()
# mock_exam_db_helper.create_tables()
# mock_exam_helper.generate_mock_exam_solution(4, "./data/papers/math_paper_2_ms.pdf")
util.utils.generate_mock_exam_files([5,6,7])