import glob
import os

from scripts import mock_exam_db_helper, exam_pdf_generator, q_id_helper

question_folder_path_pattern_qp = "./data/exam_questions/{}/{}/*_qp.png"
question_folder_path_pattern_ms = "./data/exam_questions/{}/{}/*_ms.png"


def generate_mock_exam(mock_exam_id, file_name):
    mock_exam = mock_exam_db_helper.crud_get_mock_exam(mock_exam_id)
    questions = []
    for question in mock_exam.questions:
        question_folder_path = question_folder_path_pattern_qp.format(question.past_exam_id, question.past_q_no)
        question_files = glob.glob( question_folder_path)
        questions.append( (question.mock_exam_q_no, sorted(question_files)))
    questions.sort(key=lambda x: x[0])
    exam_pdf_generator.generate_exam_pdf(mock_exam, questions, file_name, False)

def generate_mock_exam_solution(mock_exam_id, file_name):
    mock_exam = mock_exam_db_helper.crud_get_mock_exam(mock_exam_id)
    questions = []
    for question in mock_exam.questions:
        question_folder_path = question_folder_path_pattern_ms.format(question.past_exam_id, question.past_q_no)
        question_files = glob.glob( question_folder_path)
        ms_question_info = []
        for filepath in sorted(question_files):
            filename_with_ext = os.path.basename(filepath)
            q_id = filename_with_ext[filename_with_ext.index('_')+1: filename_with_ext.rindex('_')]
            q_id = str(question.mock_exam_q_no) + "_" + q_id
            q_id_string =  q_id_helper.to_printable_question_no(q_id)
            ms_question_info.append((q_id_string, filepath))
        questions.append( (question.mock_exam_q_no, ms_question_info))
    questions.sort(key=lambda x: x[0])
    exam_pdf_generator.generate_exam_pdf(mock_exam, questions, file_name, True)
