import glob

from scripts import mock_exam_db_helper, exam_pdf_generator

question_folder_path_pattern = "./data/exam_questions/{}/{}/*_qp.png"


def generate_mock_exam(mock_exam_id, file_name):
    mock_exam = mock_exam_db_helper.crud_get_mock_exam(mock_exam_id)
    questions = []
    for question in mock_exam.questions:
        question_folder_path = question_folder_path_pattern.format(question.past_exam_id, question.past_q_no)
        question_files = glob.glob( question_folder_path)
        questions.append( (question.mock_exam_q_no, question_files))
    questions.sort(key=lambda x: x[0])
    exam_pdf_generator.generate_exam_pdf(mock_exam, questions, file_name)
