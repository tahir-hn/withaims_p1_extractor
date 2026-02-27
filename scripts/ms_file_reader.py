import os
from operator import attrgetter

import pdfplumber
import re

from scripts import q_id_helper as q_h, ms_db_helper as db_h, ms_db_helper
from scripts.q_id_helper import MSQuestionIdStatus
from scripts.types import BBox, MSExamInfo, MSQuestion, MSSubQuestion



def is_empty_row(row):
    return len(row) == 0 or len(row) == sum(q is None or len(q)== 0 for q in row)

def is_headings_row(row):
    columns = []
    for cell in row:
        if cell is not None and len(cell) > 0:
            columns.append(cell)
    if len(columns) > 2:
        row_string = str(columns)
        return re.search('quest', row_string, re.IGNORECASE) and re.search('answer', row_string, re.IGNORECASE)
    return False

def get_non_empty_column_indices_from_row(row):
    columns_indices = []
    for i, cell in enumerate(row):
        if cell is not None and len(cell) > 0:
            columns_indices.append(i)
    # if len(columns_indices) < 3:
    #     columns_indices = []
    #     for i, cell in enumerate(row):
    #         if cell is not None:
    #             columns_indices.append(i)
    return columns_indices

def get_bbox_for_question(page_number, table_row, is_sub_row):
    cells_with_bbox = []
    for cell in table_row.cells:
        if cell is not None:
            cells_with_bbox.append(cell)

    if is_sub_row and len(cells_with_bbox) >= 1:
        return BBox(cells_with_bbox[0][0], cells_with_bbox[0][1], cells_with_bbox[-1][2], cells_with_bbox[0][3], page_number )

    if not is_sub_row and len(cells_with_bbox) >= 2:
        return BBox(cells_with_bbox[1][0], cells_with_bbox[1][1], cells_with_bbox[-1][2], cells_with_bbox[1][3], page_number )

    return None

def get_x0_for_row(table_row):
    cells_with_bbox = []
    for cell in table_row.cells:
        if cell is not None:
            return cell[0]

    return -1


def add_row_to_ms_item(ms_item, marks, bbox):
    # ms_item = MSItem(ms_item.q_id, ms_item.marks + marks, ms_item.page_no, ms_item.bbox)
    p_bbox = ms_item.bbox
    if p_bbox.page_no == bbox.page_no: # On Same Page
        n_bbox = BBox( p_bbox.x0, p_bbox.top, p_bbox.x1, max(p_bbox.bottom, bbox.bottom), p_bbox.page_no)
        return MSSubQuestion(ms_item.q_id, ms_item.marks + marks, n_bbox)
    # else:
    #     ms_item.bbox.append(bbox)
    return ms_item

def read_marks_value(marks_str, row):
    marks = 0
    if marks_str is None:
        non_empty_cells = [x for x in row if x is not None]
        if len(non_empty_cells) >= 3:
            marks_str = non_empty_cells[2]
    if marks_str is not None:
        for m in marks_str.split("\n"):
            mv = re.sub("[A-Za-z()]","",m)
            marks += int(mv) if len(mv) > 0 and mv.isdigit() else 0
    return marks

def get_mark_scheme_table_info(page_number, table, table_text):
    table_marks_rows = []
    table_text_marks_rows = []

    question_column = marks_column = -1

    columns_indices = []
    first_row_read = False
    for i, r in enumerate(table_text):
        if is_empty_row(r):
            continue
        elif is_headings_row(r):
            columns_indices = get_non_empty_column_indices_from_row(r)
            question_column = columns_indices[0] -1
            marks_column = columns_indices[2] -1
            first_row_read = True
            continue
        if not first_row_read:
            columns_indices = get_non_empty_column_indices_from_row(r)
            question_column = columns_indices[0]
            marks_column = columns_indices[2]
            first_row_read = True
        table_marks_rows.append(table.rows[i])
        table_text_marks_rows.append(r)

    ms_items = []
    prev_row_x0 = -1
    for i,r in enumerate(table_text_marks_rows):
        tr = table_marks_rows[i]
        non_empty_columns_count = sum(q is not None and len(q) > 0 for q in r)
        prev_q_id = ms_items[-1].q_id if len(ms_items) > 0 else ""

        question_no_str = r[question_column]
        marks = read_marks_value(r[marks_column], r)

        if question_no_str is None and non_empty_columns_count > 1:
            cls_indexes = get_non_empty_column_indices_from_row(r)
            question_no_str = r[cls_indexes[0]]

        row_x0 = get_x0_for_row(tr)
        is_sub_row =  row_x0 > 0 and prev_row_x0 > 0 and  (row_x0 > prev_row_x0 + 10)
        # print( question_no_str, row_x0, is_sub_row, prev_row_x0)

        q_id_status = q_h.inspect_ms_question_no(question_no_str, prev_q_id)
        if q_id_status == MSQuestionIdStatus.INVALID or is_sub_row: # continuation of previous question row
            if len(ms_items) > 0 :
                bbox = get_bbox_for_question(page_number, tr, True)
                last_ms_item = ms_items.pop()
                if bbox is None:
                    raise Exception("Bbox not found for sub row of {}".format(last_ms_item.question_no))
                new_last_ms_item = add_row_to_ms_item(last_ms_item, marks, bbox)
                ms_items.append(new_last_ms_item)
        else:
            question_no = q_h.read_ms_question_no_to_id(question_no_str, prev_q_id)
            bbox = get_bbox_for_question(page_number, tr, False)
            if bbox is None:
                print("Exception: Bbox not found for {}".format(question_no))

            if q_id_status == MSQuestionIdStatus.RESUMABLE and question_no == prev_q_id:
                previous_item = ms_items[-1]
                previous_item.marks += marks
                new_bbox = BBox(bbox.x0,bbox.top,bbox.x1,previous_item.bbox.bottom,bbox.page_no)
                previous_item.bbox.append(new_bbox)
            else:
                ms_items.append(MSSubQuestion(question_no, marks, bbox))
            prev_row_x0 = row_x0
    return ms_items


def is_mark_scheme_table(table_text_info):
    if table_text_info is None or len(table_text_info) == 0:
        return False

    for row in table_text_info:
        if is_empty_row(row):
            continue
        return is_headings_row(row)

    return False

def is_no_heading_mark_scheme_table(table_text_info):
    if table_text_info is None or len(table_text_info) == 0:
        return False

    one_mark_scheme_row = False
    any_non_mark_scheme_row = False
    for row in table_text_info:
        if is_empty_row(row):
            continue
        values = [x for x in row if x is not None]
        # print(len(values), values, q_h.is_exam_question_no(values[0]))
        mark_scheme_table_row = len(values) == 3 and q_h.is_exam_question_no(values[0])
        if mark_scheme_table_row:
            one_mark_scheme_row = True
        elif len(values) > 0:
            any_non_mark_scheme_row = True
    # print(any_non_mark_scheme_row, one_mark_scheme_row)
    return not any_non_mark_scheme_row and one_mark_scheme_row

def get_maximum_marks(pdf_obj):
    total_marks = 0
    i_page = pdf_obj.pages[0]
    i_page_contents = i_page.extract_text()

    regex_match = re.search('Maximum Mark:\\s*([0-9]+)', i_page_contents)
    if regex_match is not None:
        total_marks = int( regex_match.group(1))

    return total_marks


def get_list_of_questions(pdf_obj, mismatched = None):
    ms_items = []
    for page_index, page in enumerate(pdf_obj.pages):
        page_tables_texts = page.extract_tables()
        page_tables = page.find_tables()
        for i, page_tables_text in enumerate(page_tables_texts):
            page_table = page_tables[i]
            if is_mark_scheme_table(page_tables_text):
                table_ms_items = get_mark_scheme_table_info(page.page_number, page_table, page_tables_text)
                ms_items.extend(table_ms_items)
            elif is_no_heading_mark_scheme_table(page_tables_text):
                table_ms_items = get_mark_scheme_table_info(page.page_number, page_table, page_tables_text)
                ms_items.extend(table_ms_items)

    questions_list = []
    active_question = None
    for ms_item in ms_items:
        q_no = q_h.get_question_no(ms_item.q_id)
        if active_question is None:
            active_question = MSQuestion(q_no)
        elif q_no > active_question.q_no:
            questions_list.append(active_question)
            active_question = MSQuestion(q_no)

        active_question.total_marks += ms_item.marks
        active_question.sub_questions.append(ms_item)
    questions_list.append(active_question)

    questions_list = sorted(questions_list, key=attrgetter('q_no'))
    return questions_list


def get_exam_mark_scheme_info(filepath, mismatched = None):
    with pdfplumber.open(filepath) as pdf_obj:
        maximum_markas = get_maximum_marks(pdf_obj)
        questions_list =  get_list_of_questions(pdf_obj, mismatched)
        total_marks = 0
        for question in questions_list:
            total_marks += question.total_marks

        exam_id = q_h.get_exam_id_from_file_name(filepath)

        return MSExamInfo(exam_id, maximum_markas, total_marks, questions_list)

def save_exam_to_db(ms_info: MSExamInfo):
    exam_id_info = q_h.get_exam_id_info_from_exam(ms_info.exam_id)
    db_h.delete_ms_exam(exam_id_info.exam_id)

    db_h.add_ms_exam(exam_id_info, ms_info.maximum_marks, ms_info.calculated_total_marks)
    for question in ms_info.questions_list:
        db_h.add_ms_exam_question(question.q_no, exam_id_info.exam_id, question.total_marks)
        for ms_item in question.sub_questions:
            db_h.add_ms_item(ms_item.q_id, question.q_no, exam_id_info.exam_id, ms_item.marks, ms_item.bbox[0])


def export_exam_to_images(exam_id, questions_list, ms_filepath, exams_folder_path):
    exam_folder_path = os.path.join(exams_folder_path, exam_id)
    ms_exam_info = ms_db_helper.get_ms_exam_info(exam_id)

    if ms_exam_info is None:
        return False

    if len(questions_list) == 0:
        return False

    export_ms_questions_list = []
    for q_no in questions_list:
        ms_q_no = [x for x in ms_exam_info.questions_list if x.q_no == q_no]
        if len(ms_q_no) == 0:
            return False
        export_ms_questions_list.append(ms_q_no[0])

    with pdfplumber.open(ms_filepath) as pdf_obj:
        for ms_q_no in export_ms_questions_list:
            for ms_item in ms_q_no.sub_questions:
                # print( ms_q_no.q_no, ms_item.q_id, ms_item.bbox)
                save_ms_item_to_image(pdf_obj, ms_q_no.q_no, ms_item.q_id, exam_folder_path, ms_item.bbox)

    return True


def save_ms_item_to_image(pdf_obj, q_no, q_id, exam_folder_path, bbox:BBox):
    pdf_pages = [p for p in pdf_obj.pages if p.page_number == bbox.page_no]
    pdf_page = pdf_pages[0]

    question_folder_path = os.path.join(exam_folder_path, str(q_no))
    os.makedirs(question_folder_path, exist_ok=True)
    filepath = os.path.join(question_folder_path, q_id + "_ms.png")

    portion_to_save = pdf_page.within_bbox([bbox.x0, bbox.top, bbox.x1, bbox.bottom])
    im = portion_to_save.to_image(antialias=True, resolution=200)
    im.save(filepath)