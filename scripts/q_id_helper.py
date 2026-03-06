import os
import re
from enum import Enum
from typing import Any, NamedTuple

l2_l4_indices = {'':0, 'a':1, 'b':2, 'c':3, 'd':4, 'e':5, 'f':6, 'g':7, 'h':8, 'i':9, 'j':10, 'k':11, 'l':12, 'm':13, 'n':14, 'o':15, 'p':16}
inverted_l2_l4_indices = {str(value): key for key, value in l2_l4_indices.items()}

l3_indices = {'':0, 'i':1, 'ii':2, 'iii':3, 'iv':4, 'v':5, 'vi':6, 'vii':7, 'viii':8, 'ix':9, 'x':10, 'xi':11}
inverted_l3_indices = {str(value): key for key, value in l3_indices.items()}

ms_question_pattern = '^([AB])?([0-9]+)?\\(?([a-p])?\\)?(\\([ivx]+\\))?(\\([a-h]\\))?([1-9])?$'


class MSQuestionIdStatus(Enum):
    RECOGNISED = 1
    RESUMABLE = 2
    INVALID = 3

class ExamIdInfo(NamedTuple):
    exam_id: str
    exam_code: str
    paper: int
    year: int
    session : int
    variant: int

def get_exam_id_info_from_exam(exam_id):
    return ExamIdInfo(exam_id, exam_id[0:4], int(exam_id[4]), int(exam_id[5:7]), int(exam_id[7]), int( exam_id[8]))


def get_exam_id_from_file_name(file_name):
    regexMatch = re.search('([0-9]+)_P([0-9])_([0-9]+)(s|w)_([0-9]).*',file_name)
    if regexMatch is not None:
        exam_id = regexMatch.group(1) + regexMatch.group(2) + regexMatch.group(3) + ("1" if regexMatch.group(4) == "s" else "2") + regexMatch.group(5)
        return exam_id
    return None

def get_question_no(question_id):
    parts = question_id.split("_")
    if parts is not None and len(parts) > 1 and parts[0].isdigit():
        return int(parts[0])
    else:
        return 0

def get_q_no_display_str(main_q_id):
    main_q_id = int(main_q_id)
    if main_q_id > 200:
        return "B" + str(main_q_id-200)
    elif main_q_id > 100:
        return "A" + str(main_q_id-100)
    else:
        return str(main_q_id)


def get_main_question_no_from_str(q_id_str):
    q_id_str = q_id_str.strip()

    question_no_result = re.findall('[AB]?([0-9]+)[^0-9]*', q_id_str)
    question_no_result_sub = re.findall('([AB])[0-9]+[^0-9]*', q_id_str)

    if not question_no_result:
        raise Exception("Question no not found in {}".format(q_id_str))

    question_no = question_no_result[0]
    if question_no_result_sub:
        if question_no_result_sub[0] == 'A':
            question_no = int(question_no) + 100
        elif question_no_result_sub[0] == 'B':
            question_no = int(question_no) + 200

    return question_no

def to_printable_question_no(question_id):
    parts = question_id.split("_")
    if inverted_l2_l4_indices[parts[3]]:
        return "{} ({})({})({})".format(get_q_no_display_str(parts[0]), inverted_l2_l4_indices[parts[1]], inverted_l3_indices[parts[2]], inverted_l2_l4_indices[parts[3]])

    if inverted_l3_indices[parts[2]]:
        return "{} ({})({})".format(get_q_no_display_str(parts[0]), inverted_l2_l4_indices[parts[1]], inverted_l3_indices[parts[2]])

    if inverted_l2_l4_indices[parts[1]]:
        return "{} ({})".format(get_q_no_display_str(parts[0]), inverted_l2_l4_indices[parts[1]])

    return "{}".format(get_q_no_display_str(parts[0]))

def to_question_id_str(question_no, sub_question_no, sub_sub_question_no, sub_sub_sub_question_no):
    return "{}_{}_{}_{}".format(question_no, sub_question_no, sub_sub_question_no, sub_sub_sub_question_no)

def is_exam_question_no(q_id_str):
    q_id_str = q_id_str.strip().replace(" ", "")
    l1_match, l1_s_match, l2_match, l3_match, l4_match = extract_q_components_from_string(q_id_str)

    if not l1_match:
        return False

    q_id_str = q_id_str.replace(l1_match[0],"")
    if l1_s_match:
        q_id_str = q_id_str.replace(l1_s_match[0],"")

    return len(q_id_str)==0 or l4_match or l3_match or l2_match

    if l2_match:
        q_id_str = q_id_str.replace(l2_match[0],"")
    if l3_match:
        q_id_str = q_id_str.replace(l3_match[0],"")
    if l4_match:
        q_id_str = q_id_str.replace(l4_match[0],"")

    print("q_id_str", q_id_str, len(q_id_str))
    return len(q_id_str)==0


def string_to_question_id(q_id_str):
    q_id_str = q_id_str.strip()

    l1_match, l1_s_match, l2_match, l3_match, l4_match = extract_q_components_from_string(q_id_str)

    if not l1_match:
        raise Exception("Question no not found in {}".format(q_id_str))

    question_no = l1_match[0]

    if l1_s_match:
        if l1_s_match[0] == 'A':
            question_no = int(question_no) + 100
        elif l1_s_match[0] == 'B':
            question_no = int(question_no) + 200

    sub_q = l2_l4_indices[l2_match[0]] if l2_match else "0"
    sub_sub_q = l3_indices[l3_match[0].lower()] if l3_match else "0"
    sub_sub_sub_q = l2_l4_indices[l4_match[0]] if l4_match else "0"

    return "{}_{}_{}_{}".format(question_no, sub_q, sub_sub_q, sub_sub_sub_q)

def get_id_parts(prev_q_id):
    id_parts = []
    if len(prev_q_id) > 0:
        id_parts_str = prev_q_id.split("_")
        for id_part_str in id_parts_str:
            if id_part_str.isdigit():
                id_parts.append(int(id_part_str))
    while len(id_parts) < 4:
        id_parts.append(0)
    return id_parts


def inspect_ms_question_no(q_id_str, prev_q_id):
    if q_id_str is None or len(q_id_str) == 0:
        return MSQuestionIdStatus.INVALID

    q_id_str = q_id_str.replace(" ", "")

    prev_id_parts = None
    if prev_q_id:
        prev_id_parts = get_id_parts(prev_q_id)

    re_match = re.search(ms_question_pattern, q_id_str)
    if not re_match:
        return MSQuestionIdStatus.INVALID

    question_no_section = re_match.group(1)
    question_no = re_match.group(2)
    question_no_l2 = re_match.group(3)
    question_no_l3 = re_match.group(4)
    question_no_l4 = re_match.group(5)
    question_no_part_no = re_match.group(6)

    if question_no_l2 is not None and question_no is None and (prev_id_parts is None or prev_id_parts[0] == 0):
        return MSQuestionIdStatus.INVALID
    if question_no_l4 is not None and question_no_l3 is None and (prev_id_parts is None or prev_id_parts[2] == 0):
        return MSQuestionIdStatus.INVALID
    if question_no_l3 is not None and question_no_l2 is None and (prev_id_parts is None or prev_id_parts[1] == 0):
        return MSQuestionIdStatus.INVALID

    return MSQuestionIdStatus.RECOGNISED if question_no_part_no is None else MSQuestionIdStatus.RESUMABLE


def read_ms_question_no_to_id(q_id_str, prev_q_id):
    q_id_str = q_id_str.replace(" ", "")
    prev_id_parts = []
    if prev_q_id:
        prev_id_parts = get_id_parts(prev_q_id)

    re_match = re.search(ms_question_pattern, q_id_str)
    if not re_match:
        return MSQuestionIdStatus.INVALID

    question_no_section = re_match.group(1)
    question_no = re_match.group(2)
    question_no_l2 = re_match.group(3)
    question_no_l3 = re_match.group(4)
    question_no_l4 = re_match.group(5)
    question_no_part_no = re_match.group(6)

    q_id_parts = []
    if question_no:
        question_no = int(question_no)
        if question_no_section:
            if question_no_section[0] == 'A':
                question_no = int(question_no) + 100
            elif question_no_section[0] == 'B':
                question_no = int(question_no) + 200
        q_id_parts.append(question_no)
    elif prev_id_parts[0] > 0:
        q_id_parts.append( prev_id_parts[0])
    else:
        raise Exception("Question no. not found in {}".format(q_id_str))

    question_no_l3 = question_no_l3.lower().replace("(", "").replace(")", "") if question_no_l3 else None
    question_no_l4 = question_no_l4.lower().replace("(", "").replace(")", "") if question_no_l4 else None
    q_id_parts.append(l2_l4_indices[question_no_l2.lower()] if question_no_l2 else 0)
    q_id_parts.append(l3_indices[question_no_l3] if question_no_l3 else 0)
    q_id_parts.append(l2_l4_indices[question_no_l4] if question_no_l4 else 0)

    i = 0
    while i < len(q_id_parts) and i < len(prev_id_parts) and q_id_parts[i] == prev_id_parts[i]:
        i += 1
        if  i < len(q_id_parts) and q_id_parts[i] == 0 and prev_id_parts[i] > 0:
            q_id_parts[i] = prev_id_parts[i]+1
    return "{}_{}_{}_{}".format(q_id_parts[0], q_id_parts[1],q_id_parts[2],q_id_parts[3])


def extract_q_components_from_string(q_id_str) -> tuple[list[Any], list[Any], list[Any], list[Any], list[Any]]:
    l1_match = re.findall('[AB]?([0-9]+)', q_id_str)
    l1_s_match = re.findall('([AB])[0-9]+', q_id_str)
    l2_match = re.findall('\\(([a-p])\\)', q_id_str, re.IGNORECASE)
    l3_match = re.findall('\\([a-p]\\)\\(([iv]+)\\)', q_id_str, re.IGNORECASE)
    l4_match = re.findall('\\([a-p]\\)\\([iv]+\\)\\(([a-h])\\)', q_id_str, re.IGNORECASE)
    return l1_match, l1_s_match, l2_match, l3_match, l4_match


def ms_q_l2_match(q_id_str):
    pattern_1 = '[AB]?[0-9]+([a-p]).*'
    pattern_2 = '[AB]?[0-9]+\\(?([a-p])\\)?\\([ivx]+\\).*'
    pattern_3 = '[AB]?[0-9]+\\(?([a-p])\\)?)(\\([ivx]+\\))?(\\(([a-h])\\))[1-9]?'
    if re.search(pattern_1, q_id_str):
        return re.search(pattern_1, q_id_str).group(1)
    elif re.search(pattern_2, q_id_str):
        return re.search(pattern_2, q_id_str).group(1)
    else:
        return ""