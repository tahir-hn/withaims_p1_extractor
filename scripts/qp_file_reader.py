import glob
import os
import re
import statistics
from enum import IntEnum
from math import trunc
from operator import attrgetter
from turtledemo.penrose import start
from typing import NamedTuple, List

import math
import pdfplumber
from sqlalchemy import case

from scripts import q_id_helper as q_h, qp_db_helper
from scripts.types import QPExamInfo, BBox, QItem, QItemType, MSExamInfo, QPQuestion, \
    QPSubQuestion

sub_q_l2_pattern = r'(^|\s)[(]([a-p])[)](\s|$)'
sub_q_l3_pattern = r'(^|\s)[(]([ivx]{1,3})[)](\s|$)' # r'*(?<!\S)[(]([ivx]{1,3})[)](?!\S)'
sub_q_l4_pattern = r'(^|\s)[(]([a-h])[)](\s|$)'


def get_title_page_info(pdf_obj, paper_info):
    i_page = pdf_obj.pages[0]
    i_page_contents = i_page.extract_text()

    maximum_marks = 0
    duration_hours = 0
    duration_minutes = 0
    marks_listed = False
    regex_match = re.search('mark[s]? for this paper is ([0-9]+)', i_page_contents)
    if regex_match is None:
        regex_match = re.search("The maximum number of marks is ([0-9]+)", i_page_contents)

    if regex_match is not None:
        maximum_marks = int( regex_match.group(1))

    regex_match = re.search('([0-9]+) hour[s]?', i_page_contents)
    if regex_match is not None:
        duration_hours = int( regex_match.group(1))

    regex_match = re.search('([0-9]+) minutes', i_page_contents)
    if regex_match is not None:
        duration_minutes = int( regex_match.group(1))

    if re.search("(shown|given) in brackets \\[", i_page_contents):
            marks_listed = True

    paper_info.maximum_marks = maximum_marks
    paper_info.duration_hours = duration_hours
    paper_info.duration_minutes = duration_minutes
    paper_info.marks_listed = marks_listed
    paper_info.page_width = i_page.width
    paper_info.page_height = i_page.height

    return paper_info

def find_qno_in_next_page(pdf_obj, first_question_no_str, idx, q_x0, prev_r_x0):
    if idx + 1 < len(pdf_obj.pages):
        page = pdf_obj.pages[idx+1]
        search_results = page.search(first_question_no_str)
        for r in search_results:
            if q_x0 - 10 < r['chars'][0]['x0'] < q_x0 + 10 and abs(r['chars'][0]['x0'] - q_x0) < abs(prev_r_x0 - q_x0):
                return r['chars'][0]
    return None

def get_content_page_info(pdf_obj, first_question_no_str, paper_info: QPExamInfo):
    # 1. Get Special Character Position
    special_char_info = None
    for page in pdf_obj.pages:
        for c in page.chars:
            if c['text'] == "©":
                special_char_info = c
                break

    if special_char_info is None:
        raise Exception("Special Character not found")

    # 2. Get The Page No. Where 1st Question Is
    q1_info = None
    page_width=0
    page_height=0

    q_x0 = special_char_info['x0']
    for idx, page in enumerate(pdf_obj.pages[1:]):
        search_results = page.search(first_question_no_str)
        for r in search_results:
            if q_x0 - 10 < r['chars'][0]['x0'] < q_x0 + 10:
                q1_info = r['chars'][0]
                next_page_q1 = find_qno_in_next_page(pdf_obj, first_question_no_str, idx+1, q_x0, q1_info['x0'])
                if next_page_q1 is not None:
                    q1_info = next_page_q1
                page_width = page.width
                page_height = page.height
                break
        if q1_info is not None:
            break

    if q1_info is None:
        raise Exception("Could Not Locate First Question")

    paper_info.margins = BBox(special_char_info['x0']-8, q1_info['top'], page_width - (special_char_info['x0']-8), special_char_info['top'], 0)
    paper_info.q1_page_no = q1_info['page_number']
    return paper_info

def is_blank_page(page):
    return len(page.search("BLANK PAGE")) > 0

def remove_irrelevant_pages(pages, paper_info):
    exam_pages = []
    for page in pages:
        if not is_blank_page(page) and page.page_number >= paper_info.q1_page_no :
            exam_pages.append(page)
    return exam_pages

def build_page_item(item_type, value , bbox):
    v_index = (bbox.page_no * 1000) + int(bbox.top) + item_type
    return QItem(item_type, value, bbox, v_index)

def get_main_questions_x0(paper_info:QPExamInfo, exam_pages, question_nos_list):
    q_items_x0 = []
    for q_no in question_nos_list:
        q_x0s = []
        question_no_str = q_h.get_q_no_display_str(q_no)
        for page in exam_pages:
            search_results = page.search(question_no_str)
            for r in search_results:
                if abs(r['x0'] - paper_info.margins.x0) < 30:
                    q_x0s.append( r['chars'][0]['x0'])
        if len(q_x0s) > 0:
            min_x0 = min(q_x0s, key=lambda el: abs(el - paper_info.margins.x0))
            q_items_x0.append( min_x0)
    return statistics.mode(q_items_x0) if q_items_x0 else paper_info.margins.x0

def get_sub_questions_x0(paper_info:QPExamInfo, exam_pages):
    l2_items_x0 = []
    l3_items_x0 = []
    l4_items_x0 = []
    for page in exam_pages:
        results = page.search( sub_q_l3_pattern , regex=True, case=True)
        for r in results:
            if r['x0'] < paper_info.margins.x0 + 100:
                l3_items_x0.append(r['x0'])

    l3_x0 = statistics.mode(l3_items_x0) if l3_items_x0 else -1
    for page in exam_pages:
        results = page.search(sub_q_l2_pattern, regex=True, case=True)
        for r in results:
            if paper_info.margins.x0 < r['x0'] < ( l3_x0 if l3_x0 > 0 else paper_info.margins.x0 + 100 ):
                l2_items_x0.append(r['x0'])

    for page in exam_pages:
        results = page.search(sub_q_l4_pattern, regex=True, case=True)
        for r in results:
            if 0 < l3_x0 < r['x0'] < l3_x0 + 50:
                l4_items_x0.append(r['x0'])

    l2_x0 = statistics.mode(l2_items_x0) if l2_items_x0 else -1
    l4_x0 = statistics.mode(l4_items_x0) if l4_items_x0 else -1
    return l2_x0, l3_x0, l4_x0

def extract_main_questions(paper_info: QPExamInfo, exam_pages, question_nos_list):
    q_items_x0 = get_main_questions_x0(paper_info, exam_pages, question_nos_list)
    q_no_instances = {}
    # print(question_nos_list)
    for q_no in question_nos_list:
        q_items = []
        question_no_str = q_h.get_q_no_display_str(q_no)
        for page in exam_pages:
            search_results = page.search(question_no_str)
            for r in search_results:
                bbox = BBox( r['chars'][0]['x0'], r['chars'][0]['top'], r['chars'][-1]['x1'], r['chars'][0]['bottom'], page.page_number )
                if abs(r['x0'] - q_items_x0) < 30:
                    # print( q_no, question_no_str, r['chars'][0]['x0'], r['chars'][0]['adv'], r['chars'][0]['width'], r['chars'][0]['size'], position, page.page_number)
                    page_item = build_page_item(QItemType.MAIN_QUESTION, q_no, bbox)
                    q_items.append(page_item)
        q_no_instances[q_no] = q_items

    # print(q_no_instances)
    first_question_no = question_nos_list[0]
    head = q_no_instances[first_question_no][0]

    array_length = 3000 # = math.floor(1000/10) * 30
    sparse_array = [None] * array_length
    for q_no in question_nos_list[1:]:
        if q_no_instances[q_no]:
            for q_item in q_no_instances[q_no]:
                q_item_index = math.floor(q_item.v_index/10)
                if sparse_array[q_item_index] is None:
                    sparse_array[q_item_index] = []
                sparse_array[q_item_index].append(q_item)

    questions_list = build_questions_list_by_mode_position(1, question_nos_list, head, 0, sparse_array, q_items_x0)
    # if len(questions_list) != len(question_nos_list):
    #     raise Exception('Question number item not equal to question number list')
    return questions_list

def build_questions_list_by_mode_position(q_no_index, question_nos_list, head_item, sparse_array_index, sparse_array, q_items_x0):
    q_items_list = []

    if q_no_index < len(question_nos_list):
        q_no = question_nos_list[q_no_index]
        for i in range(sparse_array_index, len(sparse_array)):
            if sparse_array[i] is not None:
                q_items = [x for x in sparse_array[i] if x.value == q_no]
                if len(q_items) > 0:
                    q_items_list.append( (q_items[0], i))

    if not q_items_list:
        return [head_item]
    else:
        results_lists = []
        results_x0s_avg = []
        for item in q_items_list:
            result = build_questions_list_by_mode_position(q_no_index + 1, question_nos_list, item[0], item[1] + 1, sparse_array, q_items_x0)
            result.insert(0, head_item)
            results_lists.append(result)
            x0_avg = statistics.mean([abs(x.bbox.x0-q_items_x0) for x in result])
            results_x0s_avg.append(  x0_avg)
        if len(results_lists) > 0 :
            full_list_size = len(question_nos_list) - q_no_index +1
            valid_results = []
            valid_results_x0s = []
            results_found = False

            while len(valid_results) == 0 and full_list_size > 0:
                for i in range(0, len(results_lists)):
                    if len(results_lists[i]) >= full_list_size - 1:
                        valid_results.append(results_lists[i])
                        valid_results_x0s.append(results_x0s_avg[i])
                full_list_size -= 1

            min_val = min(valid_results_x0s)
            best_result = valid_results_x0s.index(min_val)

            # output_log = []
            # for i, result in enumerate(valid_results[best_result]):
            #     output_log.append( (result.value, math.floor( result.bbox.x0), math.floor( result.bbox.top), result.bbox.page_no) )
            # if question_nos_list[q_no_index] == 3:
            #     print(output_log)
            # print(results_lists[best_result])
            return valid_results[best_result]
        else:
            return [head_item]

def extract_sub_questions(paper_info: QPExamInfo, exam_pages):
    l2_x0, l3_x0, l4_x0 = get_sub_questions_x0(paper_info, exam_pages)
    q_items = []
    # print(paper_info.margins.x0, l2_x0, l3_x0, l4_x0)

    if l3_x0 > 0 and  l4_x0 > 0 and abs(l4_x0 - l3_x0) > 10:
        for page in exam_pages:
            results = page.search(sub_q_l4_pattern, regex=True, case=True)
            for r in results:
                position = BBox(r['x0'], r['top'], r['x1'], r['bottom'], page.page_number )
                if l3_x0 + 10 < r['x0'] and  abs(r['x0'] - l4_x0) < 20:
                    text = re.search(sub_q_l4_pattern, r['text']).group(2)
                    page_item = build_page_item(QItemType.L4_QUESTION, q_h.l2_l4_indices[text],position)
                    q_items.append(page_item)

    if 0 < l2_x0 < l3_x0 and l3_x0 > 0:
        for page in exam_pages:
            results = page.search(sub_q_l3_pattern, regex=True, case=True)
            for r in results:
                position = BBox( r['x0'], r['top'], r['x1'], r['bottom'], page.page_number )
                if  abs(r['x0'] - l3_x0) < (50 if 'x' not in r['text'].lower() else 10):# and is_well_spaced_text(position, page):
                    text = re.search(sub_q_l3_pattern, r['text']).group(2)
                    page_item = build_page_item(QItemType.L3_QUESTION, q_h.l3_indices[text], position)
                    q_items.append(page_item)

    if l2_x0 > 0:
        for page in exam_pages:
            results = page.search(sub_q_l2_pattern, regex=True, case=True)
            for r in results:
                position = BBox(  r['x0'], r['top'], r['x1'], r['bottom'], page.page_number )
                if (l3_x0 < 0 or r['x0'] <  l3_x0 )  and abs(r['x0'] - l2_x0) < (30 if 'i' not in r['text'].lower() else 10):# and is_well_spaced_text(position, page):
                    text = re.search(sub_q_l2_pattern, r['text']).group(2)
                    page_item = build_page_item(QItemType.L2_QUESTION, q_h.l2_l4_indices[text], position)
                    q_items.append(page_item)

    return q_items

def extract_marks_info(paper_info, exam_pages):
    q_items = []
    for page in exam_pages:
        results = page.search("\\[[0-9]{1,2}\\]", regex=True, case=True)
        for r in results:
            # print(page.page_number, r['text'],r['x0'], r['top'], r['x1'], r['bottom'])
            # if  abs( paper_info.margins.x1 - r['x1']) < 100:
            bbox = BBox( r['x0'], r['top'], r['x1'], r['bottom'], page.page_number )
            text = re.search("\\[([0-9]{1,2})\\]", r['text']).group(1)
            page_item = build_page_item(QItemType.MARKS, int(text),  bbox)
            q_items.append(page_item)
            # else:
            #     print(page.page_number, r['text'],r['x0'], r['top'], r['x1'], r['bottom'])

        results = page.search("\\[[Total:\\s]+[0-9]{1,2}\\]", regex=True, case=True)
        for r in results:
            # if  abs( paper_info.margins.x1 - r['x1']) < 100:
            bbox = BBox(  r['x0'], r['top'], r['x1'], r['bottom'], page.page_number )
            text = re.search("\\[[Ttotal :]+([0-9]{1,2})\\]", r['text']).group(1)
            page_item = build_page_item(QItemType.TOTAL_MARKS, int(text),  bbox)
            q_items.append(page_item)

    # for item in q_items:
    #     print(item.page_number, "- "*item.item_type, item.id)
    return q_items

def merge_and_sort_q_items(main_q_items, sub_q_items, marks_items):
    q_items = []
    q_items.extend(main_q_items)
    q_items.extend(sub_q_items)
    q_items.extend(marks_items)

    q_items.sort(key=lambda x: x.v_index)


    for i in range(1, len(q_items)):
        item = q_items[i]
        p_item = q_items[i-1]
        if item.item_type == QItemType.TOTAL_MARKS and p_item.item_type != QItemType.MARKS:
            q_items[i] = build_page_item(QItemType.MARKS, item.value,  item.bbox)

    q_items_s1 = []
    for i  in range(0, len(q_items)):
        if q_items[i].item_type == QItemType.MARKS and i+1 < len(q_items) and q_items[i + 1].item_type == QItemType.MARKS:
            q_items[i + 1] = build_page_item(q_items[i + 1].item_type, q_items[i].value + q_items[i+1].value,  q_items[i+1].bbox)
            continue
        q_items_s1.append(q_items[i])


    q_items_s2 = []
    for i  in range(0, len(q_items_s1)):
        if 0 < i < len(q_items_s1)-1 and q_items_s1[i].item_type == QItemType.MARKS and q_items_s1[i - 1].item_type == QItemType.MAIN_QUESTION:
            if q_items_s1[i + 1].item_type == QItemType.L4_QUESTION or q_items_s1[i + 1].item_type == QItemType.L3_QUESTION or q_items_s1[i + 1].item_type == QItemType.L2_QUESTION:
                continue
        q_items_s2.append(q_items_s1[i])

    q_items_s3 = []
    keep_skipping = False
    for i  in range(0, len(q_items_s2)):
        if q_items_s2[i].item_type == QItemType.MAIN_QUESTION:
            keep_skipping = False
        if not keep_skipping:
            q_items_s3.append(q_items_s2[i])
        if i < len(q_items_s2)-1 and q_items_s2[i].item_type == QItemType.TOTAL_MARKS and q_items_s2[i + 1].item_type != QItemType.MAIN_QUESTION:
            keep_skipping = True


    q_items_s4 = []
    expecting_new_l4_item = False
    for item  in q_items_s3:
        match item.item_type:
            case QItemType.L3_QUESTION:
                expecting_new_l4_item = True
            case QItemType.L4_QUESTION:
                if expecting_new_l4_item:
                        if item.value != 1:
                            continue
                        else:
                            expecting_new_l4_item = False
        q_items_s4.append(item)

    # item_types = ["", "  - {}", "  -- {}", "  --- {}", "  ---- {}", "  --------- [{}]", "  ----------- [Total: {}]" ]
    # for item in q_items_s3:
    #     print(item.bbox.page_no, item_types[item.item_type].format(item.value) , "\t", item.bbox.x0, item.bbox.top)


    return q_items_s4

def calculate_sub_q_bbox_list(paper_info: QPExamInfo, curr_q_l1:QItem, curr_q_l2:QItem, curr_q_l3:QItem, curr_q_l4:QItem, curr_marks:QItem):
    q_l1 = curr_q_l1.value if curr_q_l1 is not None else 0
    q_l2 = curr_q_l2.value if curr_q_l2 is not None else 0
    q_l3 = curr_q_l3.value if curr_q_l3 is not None else 0
    q_l4 = curr_q_l4.value if curr_q_l4 is not None else 0

    bbox_start = None
    if q_l2 > 0 and q_l3 > 0 and q_l4 > 0:
        if q_l2 == q_l3 == q_l4 == 1:
            bbox_start = curr_q_l1
        elif q_l3 == q_l4 == 1:
            bbox_start = curr_q_l2
        elif q_l4 == 1:
            bbox_start = curr_q_l3
        else:
            bbox_start = curr_q_l4
    elif q_l2 > 0 and q_l3 > 0:
        if q_l2 == q_l3 == 1:
            bbox_start = curr_q_l1
        elif q_l3 == 1:
            bbox_start = curr_q_l2
        else:
            bbox_start = curr_q_l3
    elif q_l2 > 0:
        bbox_start = curr_q_l1 if q_l2 == 1 else curr_q_l2
    else:
        bbox_start = curr_q_l1

    bbox_end = curr_marks

    if bbox_start.bbox.page_no > bbox_end.bbox.page_no:
        raise Exception("Bbox start page number is greater than Bbox end")

    bbox_list = []
    for i in range(bbox_start.bbox.page_no, bbox_end.bbox.page_no + 1):
        if i == bbox_start.bbox.page_no == bbox_end.bbox.page_no:
            bbox_list.append(BBox( bbox_start.bbox.x0, bbox_start.bbox.top, paper_info.margins.x1, bbox_end.bbox.bottom, bbox_start.bbox.page_no))
        elif i == bbox_start.bbox.page_no:
            bbox_list.append(BBox( bbox_start.bbox.x0, bbox_start.bbox.top, paper_info.margins.x1, paper_info.margins.bottom, bbox_start.bbox.page_no))
        elif i == bbox_end.bbox.page_no:
            bbox_list.append(BBox( paper_info.margins.x0, paper_info.margins.top, paper_info.margins.x1, bbox_end.bbox.bottom, bbox_end.bbox.page_no))
        else:
            bbox_list.append(BBox( paper_info.margins.x0, paper_info.margins.top,  paper_info.margins.x1, paper_info.margins.bottom, i))
    return bbox_list

def trim_bbox(bbox: BBox, pdf_obj):
    pdf_pages = [p for p in pdf_obj.pages if p.page_number == bbox.page_no]
    pdf_page = pdf_pages[0]

    new_bottom = bbox.bottom - 10
    while new_bottom > bbox.top:
        cropped_page = pdf_page.crop([bbox.x0, new_bottom, bbox.x1, bbox.bottom])
        bbox_text = cropped_page.extract_text()
        if len(bbox_text.strip()) == 0 and len(cropped_page.lines) == 0 and len(cropped_page.rects) == 0  and len(cropped_page.images) == 0 and len(cropped_page.curves) == 0 :
            bbox = BBox(bbox.x0, bbox.top, bbox.x1, new_bottom, bbox.page_no)
            new_bottom = new_bottom - 10
        else:
            break

    return bbox


def build_questions_list(paper_info: QPExamInfo, main_q_list, pdf_obj):
    # item_types = ["", "  - {}", "  -- {}", "  --- {}", "  ---- {}", "  --------- [{}]", "  ----------- [Total: {}]" ]
    # for item in main_q_list:
    #     print(item.bbox.page_no, item_types[item.item_type].format(item.value) )
    questions = []
    individual_question_marks = 1

    for i in range (0, len(main_q_list)):
        curr_main_q = main_q_list[i]
        next_main_q = main_q_list[i+1] if i+1 < len(main_q_list) else None

        curr_question = QPQuestion(curr_main_q.value)
        q_id = q_h.to_question_id_str(curr_main_q.value, 0, 0, 0)
        if next_main_q is None:
            bbox = BBox(curr_main_q.bbox.x0, curr_main_q.bbox.top, paper_info.margins.x1, paper_info.margins.bottom - 10, curr_main_q.bbox.page_no)
            bbox = trim_bbox(bbox, pdf_obj)
            curr_question.sub_questions.append(QPSubQuestion(q_id, individual_question_marks, [bbox]))
        elif curr_main_q.bbox.page_no == next_main_q.bbox.page_no:
            bbox = BBox(curr_main_q.bbox.x0, curr_main_q.bbox.top, paper_info.margins.x1, next_main_q.bbox.top - 10, curr_main_q.bbox.page_no)
            bbox = trim_bbox(bbox, pdf_obj)
            curr_question.sub_questions.append(QPSubQuestion(q_id, individual_question_marks, [bbox]))
        elif curr_main_q.bbox.page_no + 1 == next_main_q.bbox.page_no:
            bbox = BBox(curr_main_q.bbox.x0, curr_main_q.bbox.top, paper_info.margins.x1, paper_info.margins.bottom - 10, curr_main_q.bbox.page_no)
            bbox2 = BBox(paper_info.margins.x0, paper_info.margins.top, paper_info.margins.x1, next_main_q.bbox.top - 10, next_main_q.bbox.page_no)
            bbox = trim_bbox(bbox, pdf_obj)
            bbox_list = [bbox]
            if abs(bbox2.bottom - bbox2.top) > 60:
                bbox2 = trim_bbox(bbox2, pdf_obj)
                bbox_list.append(bbox2)
            curr_question.sub_questions.append(QPSubQuestion(q_id, individual_question_marks, bbox_list))
        # elif curr_main_q.bbox.page_no + 3 == next_main_q.bbox.page_no:
        #     bbox = BBox(curr_main_q.bbox.x0, curr_main_q.bbox.top, paper_info.margins.x1, paper_info.margins.bottom, curr_main_q.bbox.page_no)
        #     bbox1 = BBox(paper_info.margins.x0, paper_info.margins.top, paper_info.margins.x1, paper_info.margins.bottom, curr_main_q.bbox.page_no + 1)
        #     bbox2 = BBox(paper_info.margins.x0, paper_info.margins.top, paper_info.margins.x1, paper_info.margins.bottom, curr_main_q.bbox.page_no + 2)
        #     bbox3 = BBox(paper_info.margins.x0, paper_info.margins.top, next_main_q.bbox.x0, next_main_q.bbox.top, next_main_q.bbox.page_no)
        #     curr_question.sub_questions.append(ExamSubQuestion(q_id, individual_question_marks, [bbox, bbox1, bbox2, bbox3]))
        else:
            # print(paper_info.filepath, q_id, curr_main_q.bbox.page_no, next_main_q.bbox.page_no)
            raise Exception("{} Unsusual two page difference in MCQ Paper Questions {}{} {}{}".format(paper_info.exam_id, curr_main_q.value, curr_main_q.bbox.page_no, next_main_q.value, next_main_q.bbox.page_no))

        questions.append(curr_question)
    return questions

def build_adv_questions_list(paper_info: QPExamInfo, main_q_list, sub_q_list, marks_list):
    all_items = merge_and_sort_q_items(main_q_list, sub_q_list, marks_list)
    # item_types = ["", "  - {}", "  -- {}", "  --- {}", "  ---- {}", "  --------- [{}]", "  ----------- [Total: {}]" ]
    # for item in all_items:
    #     print(item.bbox.page_no, item_types[item.item_type].format(item.value) , "\t", item.bbox.x0, item.bbox.top)
    questions = []
    curr_question = None
    prev_question = None
    curr_q_no = curr_q_l2 = curr_q_l3 = curr_q_l4 = None
    for q in all_items:
        match q.item_type:
            case QItemType.MAIN_QUESTION:
                curr_q_no = q
                if curr_question is not None:
                    questions.append(curr_question)
                prev_question = curr_question
                curr_question = QPQuestion(q.value)
                curr_q_l2 = None
                curr_q_l3 = None
                curr_q_l4 = None
            case QItemType.L2_QUESTION:
                if curr_q_no is None:
                    continue
                curr_q_l2 = q
                curr_q_l3 = None
                curr_q_l4 = None
            case QItemType.L3_QUESTION:
                if curr_q_l2 is None:
                    continue
                curr_q_l3 = q
                curr_q_l4 = None
            case QItemType.L4_QUESTION:
                if curr_q_l3 is None:
                    continue
                curr_q_l4 = q
            case QItemType.MARKS:
                q_no = curr_q_no.value if curr_q_no is not None else 0
                q_l2 = curr_q_l2.value if curr_q_l2 is not None else 0
                q_l3 = curr_q_l3.value if curr_q_l3 is not None else 0
                q_l4 = curr_q_l4.value if curr_q_l4 is not None else 0
                bbox_list = calculate_sub_q_bbox_list(paper_info,curr_q_no, curr_q_l2, curr_q_l3, curr_q_l4, q)

                if q_l2 > 0 and  q_l3 > 0 and q_l4 > 0:
                    q_id = q_h.to_question_id_str(q_no, q_l2, q_l3, q_l4)
                    curr_question.sub_questions.append(QPSubQuestion(q_id, q.value, bbox_list))
                elif q_l2 > 0 and  q_l3 > 0:
                    q_id = q_h.to_question_id_str(q_no, q_l2, q_l3, 0)
                    curr_question.sub_questions.append(QPSubQuestion(q_id, q.value, bbox_list))
                elif q_l2 > 0:
                    q_id = q_h.to_question_id_str(q_no, q_l2, 0, 0)
                    curr_question.sub_questions.append(QPSubQuestion(q_id, q.value, bbox_list))
                else:
                    q_id = q_h.to_question_id_str(q_no, 0, 0, 0)
                    curr_question.sub_questions.append(QPSubQuestion(q_id, q.value, bbox_list))
            case QItemType.TOTAL_MARKS:
                if curr_question is not None:
                    curr_question.maximum_marks = q.value

    if curr_question is not None:
        questions.append(curr_question)

    # for q in questions:
    #     for sq in q.sub_questions:
    #         # print( q_h.to_printable_question_no( sq.q_id), sq.marks, sq.bbox_list[0].page_no)
    #         for bbox in sq.bbox_list:
    #             print( q_h.to_printable_question_no( sq.q_id), bbox)
    for i in range (len(questions)-1, -1 , -1):
        for sub_q in questions[i].sub_questions:
            is_unique =  sum(sub_q.q_id == sq.q_id for sq in questions[i].sub_questions) == 1
            if not is_unique:
                print(questions[i].sub_questions)
                print ("{} - {} has duplicate parts {}. Ignoring this questions".format(paper_info.exam_id, questions[i].q_no, sub_q.q_id))
                questions.remove(questions[i])
                break

    for q in questions:
        marks = 0
        for item in q.sub_questions:
            marks += item.marks
        q.total_marks = marks
    return questions

def get_exam_paper_info(filepath, ms_info:MSExamInfo):
    with pdfplumber.open(filepath) as pdf_obj:
        exam_id = q_h.get_exam_id_from_file_name(filepath)
        paper_info = QPExamInfo(exam_id)
        get_title_page_info(pdf_obj, paper_info)

        question_nos_list = sorted([q.q_no for q in ms_info.questions_list])
        q1_no_title = q_h.get_q_no_display_str(question_nos_list[0])
        paper_info = get_content_page_info(pdf_obj, q1_no_title, paper_info)

        exam_pages = remove_irrelevant_pages(pdf_obj.pages, paper_info)
        main_q_list =  extract_main_questions(paper_info, exam_pages, question_nos_list)


        questions_list = None
        if paper_info.marks_listed:
            sub_q_list =  extract_sub_questions(paper_info, exam_pages)
            marks_list =  extract_marks_info(paper_info, exam_pages)
            questions_list = build_adv_questions_list(paper_info, main_q_list, sub_q_list, marks_list)
        else:
            questions_list = build_questions_list(paper_info, main_q_list, pdf_obj)

        questions_list = sorted(questions_list, key=attrgetter('q_no'))
        paper_info.total_marks = 0
        for q in questions_list:
            paper_info.total_marks += q.total_marks
        paper_info.questions_list = questions_list

        return paper_info

def save_exam_to_db(paper_info: QPExamInfo):
    exam_id_info = q_h.get_exam_id_info_from_exam(paper_info.exam_id)
    qp_db_helper.delete_qp_exam(exam_id_info.exam_id)

    qp_db_helper.add_qp_exam(paper_info, exam_id_info)
    for question in paper_info.questions_list:
        qp_db_helper.add_qp_question(question.q_no, exam_id_info.exam_id, question.maximum_marks, question.total_marks)
        for sub_q in question.sub_questions:
            qp_db_helper.add_qp_sub_question( sub_q.q_id, question.q_no, exam_id_info.exam_id, sub_q.marks, sub_q.bbox_list)


def export_exam_to_images(exam_id, questions_list, qp_filepath, exam_folder_path):
    qp_exam_info = qp_db_helper.get_qp_exam_info(exam_id)

    if qp_exam_info is None:
        return False

    # if len(questions_list) == 0:
    #     return False

    # export_qp_questions_list = []
    # for q_no in questions_list:
    #     question_objs = [x for x in qp_exam_info.questions_list if x.q_no == q_no]
    #     if len(question_objs) == 0:
    #         return False
    #     export_qp_questions_list.append(question_objs[0])

    with pdfplumber.open(qp_filepath) as pdf_obj:
        for question_objs in qp_exam_info.questions_list:
            for sub_q in question_objs.sub_questions:
                # print( question_objs.q_no, sub_q.q_id, sub_q.bbox_list)
                save_qp_sub_q_to_image(pdf_obj,  question_objs.q_no, sub_q.q_id, exam_folder_path, sub_q.bbox_list, qp_exam_info.margins)

    return True


def save_qp_sub_q_to_image(pdf_obj, q_no, q_id, exam_folder_path, bboxes:list[BBox], margins:BBox):
    question_folder_path = os.path.join(exam_folder_path, str(q_no))
    os.makedirs(question_folder_path, exist_ok=True)

    parts = q_id.split("_")
    is_first_part = len(parts) == 4 and int(parts[1]) < 2 and int(parts[2]) < 2 and int(parts[3]) < 2
    bboxes = sorted(bboxes, key=lambda bbox: bbox.x0 + (bbox.page_no*1000))
    for i in range(0, len(bboxes)):
        pdf_pages = [p for p in pdf_obj.pages if p.page_number == bboxes[i].page_no]
        pdf_page = pdf_pages[0]
        filepath = os.path.join(question_folder_path, q_id + "_" + str(i) + "_qp.png")

        # if i==0 and is_first_part:
        #     bboxes[i].x0 += 15

        # if i==0 and is_first_part:
        #     im.draw_rect(bbox_or_obj, fill={color}, stroke={color}, stroke_width=1)
        # bboxes[i].x0 = margins.x0

        portion_to_save = pdf_page.within_bbox([margins.x0, bboxes[i].top-7, margins.x1, bboxes[i].bottom+7])
        im = portion_to_save.to_image(antialias=True, resolution=1080)
        if i==0 and is_first_part:
            new_x0 = bboxes[i].x0
            im.draw_rect([new_x0, bboxes[i].top, new_x0+15 , bboxes[i].top +15], fill=(255,255,255), stroke=(255,255,255))
        im.save(filepath)

def extract_exam_questions_text(exam_id, questions_list, qp_filepath, exam_folder_path):
    qp_exam_info = qp_db_helper.get_qp_exam_info(exam_id)

    if qp_exam_info is None:
        return None

    if len(questions_list) == 0:
        return None

    export_qp_questions_list = []
    for q_no in questions_list:
        question = [x for x in qp_exam_info.questions_list if x.q_no == q_no]
        if len(question) == 0:
            return None
        export_qp_questions_list.append(question[0])

    result = []
    with pdfplumber.open(qp_filepath) as pdf_obj:
        for question in export_qp_questions_list:
            result.append(extract_question_text(pdf_obj, question, exam_id))

    return result


def extract_question_text(pdf_obj, question:QPQuestion, exam_id):
    result=[]
    for sub_q in question.sub_questions:
        bboxes = sorted(sub_q.bbox_list, key=lambda bbox: bbox.x0 + (bbox.page_no*1000))
        for bbox in bboxes:
            pdf_pages = [p for p in pdf_obj.pages if p.page_number == bbox.page_no]
            pdf_page = pdf_pages[0]
            cropped_page = pdf_page.within_bbox([bbox.x0, bbox.top - 5, bbox.x1 + 5, bbox.bottom +5])
            bbox_text = cropped_page.extract_text()
            result.append(bbox_text)
    return exam_id, question.q_no, '\n'.join(result)
