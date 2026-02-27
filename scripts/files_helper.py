import os
import glob
import re

EXAM_FILES_FOLDER_PATH = "../past_exams/"
paper_filenames_template = "{}_P{}_{}{}*_[1-9]_qp.pdf"
ms_filenames_template = "{}_P{}_{}{}*_[1-9]_ms.pdf"
exam_info_file_extension = ".yaml"

# exam_code : 4-digit number
# year : 15 to 26
# session : a or w or s
def validate_exams_folder(exam_code, paper_no):
    exams_folder_path = EXAM_FILES_FOLDER_PATH + exam_code + "_P" + paper_no

    if not os.path.isdir(exams_folder_path):
        return True, "Past exams not found for Exam {}".format(exam_code)

    # exams_file_path = os.path.join(EXAM_FILES_FOLDER_PATH, exam_code + exam_info_file_extension)
    # if not os.path.exists(exams_file_path):
    #     return True, "exam info file not found for Exam {}".format(exam_code)

    return False, None

def get_paper_ms_file_names(exam_code, year, session, paper_no):
    exams_folder_path = EXAM_FILES_FOLDER_PATH + exam_code + "_P" + paper_no + "/"
    paper_filenames_pattern = paper_filenames_template.format( exam_code, paper_no, year, session )
    ms_filenames_pattern = ms_filenames_template.format( exam_code, paper_no, year, session)

    paper_files = glob.glob(os.path.join(exams_folder_path, paper_filenames_pattern))
    ms_files = glob.glob(os.path.join(exams_folder_path, ms_filenames_pattern))

    return paper_files, ms_files

def validate_exam_files(paper_files, ms_files):
    if len(paper_files) == 0:
        return True, "No paper files found"

    if len(ms_files) == 0:
        return True, "No mark scheme files found"

    for p_file in paper_files:
        ms_file = p_file.replace("_qp.", "_ms.")
        if ms_file not in ms_files:
            return True, "Error: Mark scheme file not found for {}".format(p_file)

    return False, None


def pair_paper_and_ms_files(paper_files, ms_files):
    exams = []

    for p_file in paper_files:
        ms_file = p_file.replace("_qp.", "_ms.")
        if ms_file in ms_files:
            exams.append((p_file, ms_file))
    return exams










# Filter the list

#
# for original_filename in original_filenames:
#     regexMatch = re.search('(.*)_s([0-9]+)(.*)', original_filename)
#     if regexMatch is None:
#         print("Error: Filename {} did not match".format(original_filenames))
#         sys.exit()
#     new_filename = regexMatch.group(1) + "_" + regexMatch.group(2) + "s" + regexMatch.group(3)
#     os.rename(original_filename, new_filename)