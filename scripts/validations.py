from scripts import ms_file_reader, qp_file_reader
from scripts import q_id_helper as q_h

def validate_mark_scheme_marks(exams_list, debug):
    exams_with_maximum_marks_known = 0
    exams_with_full_marks = 0
    exam_with_exceeding_marks = 0
    exam_with_incomplete_marks = 0

    for exam in exams_list:
        ms_exam_info = ms_file_reader.get_exam_mark_scheme_info(exam)


        if debug:
            print("{} : {}-{}  {}".format(exam, ms_exam_info.maximum_marks, ms_exam_info.maximum_marks, [x.maximum_marks for x in ms_exam_info.questions_list]))
        exams_with_maximum_marks_known += 1
        if ms_exam_info.maximum_marks == ms_exam_info.maximum_marks:
            exams_with_full_marks += 1
        elif ms_exam_info.maximum_marks < ms_exam_info.maximum_marks:
            exam_with_exceeding_marks += 1
        else:
            exam_with_incomplete_marks += 1

    print("Total Exams Checked: {} - Full Marks Exams {}  - Optional Question Exams {} - Incomplete Marks Exams {}".format(exams_with_maximum_marks_known, exams_with_full_marks,exam_with_exceeding_marks, exam_with_incomplete_marks))


def validate_unique_ms_items(exams_list, debug = False):
    for exam in exams_list:
        ms_exam_info = ms_file_reader.get_exam_mark_scheme_info(exam)
        duplicate_found = False
        for question in ms_exam_info.questions_list:
            ms_item_ids = []
            for sub_question in question.sub_questions:
                if sub_question.q_id in ms_item_ids:
                    duplicate_found = True
                    if debug:
                        print("{} - {} is a repeat, page {}".format(exam, q_h.to_printable_question_no(sub_question.q_id), sub_question.bbox_list[0].page_no))
                ms_item_ids.append(sub_question.q_id)
        if duplicate_found:
            print(exam)

def validate_duplicate_ms_items(exams_list):
    for exam in exams_list:
        mismatched = []
        ms_exam_info = ms_file_reader.get_exam_mark_scheme_info(exam, mismatched)
        if len(mismatched) != 0:
            print(exam)
            for mismatch in mismatched:
                print("\t", mismatch)


def validate_mark_scheme_questions(exams_list, debug):
    for exam in exams_list:
        ms_exam_info = ms_file_reader.get_exam_mark_scheme_info(exam[1])
        print("{} - Questions: {} \tSub Questions - {}".format(exam[1], len(ms_exam_info.questions_list), [len(x.sub_questions) for x in ms_exam_info.questions_list]))

def validate_mark_scheme_question_bboxes(exams_list, debug):
    all_bboxes_count_list = [0,0,0,0,0,0,0,0,0,0,0]
    all_sub_questions_count = 0

    for exam in exams_list:

        ms_exam_info = ms_file_reader.get_exam_mark_scheme_info(exam[1])

        bboxes_count_list = [0,0,0,0,0,0,0,0,0,0,0]
        total_bboxes_count = 0
        sub_questions_count = 0
        for question in ms_exam_info.questions_list:
            for sub_question in question.sub_questions:
                sub_questions_count += 1
                bboxes_count_list[len(sub_question.bbox_list)] += 1
                total_bboxes_count += len(sub_question.bbox_list)

        all_sub_questions_count += sub_questions_count
        for i in range(0, len(all_bboxes_count_list)):
            all_bboxes_count_list[i] += bboxes_count_list[i]

        if debug or sum(bboxes_count_list[2:]) != 0 or bboxes_count_list[0] != 0:
            print("{} - Sub Questions: {} - Total Bboxes - {} \t   {}".format(exam[1], sub_questions_count, total_bboxes_count, bboxes_count_list))

    print("{} exams, {} Sub Questions, {} Bboxes -  \t  {}".format( len(exams_list), all_sub_questions_count, sum(all_bboxes_count_list), all_bboxes_count_list))


def compare_paper_question_and_mark_scheme(qp_question: qp_file_reader.QPQuestion, ms_question: ms_file_reader.MSQuestion, q_h=None):
    has_error = False
    error_msgs = []

    if qp_question.q_no != ms_question.q_no:
        return True, "Question No doe not match paper q no {}, mark scheme question no {}".format(qp_question.q_no, ms_question.q_no)

    if len(qp_question.sub_questions) != len(ms_question.sub_questions):
        error_msgs.append( "{} - Number of question parts are not same. Paper {}, MS {}".format(qp_question.q_no, len(qp_question.sub_questions), len(ms_question.sub_questions)))

    for sub_q in qp_question.sub_questions:
        ms_sub_q = ms_question.get_sub_question(sub_q.q_id)
        if ms_sub_q is None:
            has_error = True
            error_msgs.append("{} - not found in Marks Scheme".format(q_h.to_printable_question_no(sub_q.q_id)))
        elif sub_q.marks != ms_sub_q.marks:
            has_error = True
            error_msgs.append("{} - Marks mismatch, Marks in Paper : {}, Marks in MArk Schemes: {}".format(q_h.to_printable_question_no(sub_q.q_id), sub_q.marks, ms_sub_q.marks))
    return has_error, error_msgs
