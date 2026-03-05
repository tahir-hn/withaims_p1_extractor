from enum import IntEnum
from typing import NamedTuple, List

class BBox:
    x0: float
    top: float
    x1: float
    bottom: float
    page_no : int

    def __init__(self, x0, top, x1, bottom, page_no):
        self.x0 = x0
        self.top = top
        self.x1 = x1
        self.bottom = bottom
        self.page_no = page_no

    def __repr__(self):
        return f'BBOX{self.x0}, {self.top}, {self.x1}, {self.bottom}, {self.page_no}'



class MSSubQuestion:
    q_id: str
    marks: int
    bbox: BBox

    def __init__(self, q_id, marks, bbox):
        self.q_id = q_id
        self.marks = marks
        self.bbox = bbox



class QPSubQuestion:
    q_id: str
    marks: int
    bbox_list: List[BBox]

    def __init__(self, q_id, marks, bbox_list):
        self.q_id = q_id
        self.marks = marks
        self.bbox_list = bbox_list

    def __repr__(self):
        return f'QPSubQuestion: {self.q_id}, {self.marks}, {self.bbox_list}'

class QPQuestion:
    q_no: int
    maximum_marks: int
    total_marks: int
    sub_questions: List[QPSubQuestion]

    def __init__(self, q_no):
        self.q_no = q_no
        self.maximum_marks = 0
        self.total_marks = 0
        self.sub_questions = []


class MSQuestion:
    q_no: int
    total_marks: int
    sub_questions: List[MSSubQuestion]

    def __init__(self, q_no):
        self.q_no = q_no
        self.total_marks = 0
        self.sub_questions = []

    def get_sub_question(self, q_id):
        for sub_q in self.sub_questions:
            if sub_q.q_id == q_id:
                return sub_q
        return None


class MSExamInfo:
    exam_id : str
    maximum_marks: int
    calculated_total_marks: int
    questions_list: List[MSQuestion]
    total_marks_tally: bool

    def __init__(self, exam_id, maximum_marks, calculated_total_marks, questions_list):
        self.exam_id = exam_id
        self.maximum_marks = maximum_marks
        self.calculated_total_marks = calculated_total_marks
        self.questions_list = questions_list
        self.total_marks_tally = maximum_marks == calculated_total_marks

class QPExamInfo:
    exam_id : str
    maximum_marks : int
    total_marks: int
    duration_hours : int
    duration_minutes : int
    marks_listed : bool
    page_width : float
    page_height : float
    q1_page_no: int
    q1_x0: int
    margins : BBox
    questions_list: List[QPQuestion]

    def __init__(self, exam_id):
        self.exam_id = exam_id


class QItemType(IntEnum):
    MAIN_QUESTION = 1
    L2_QUESTION = 2
    L3_QUESTION = 3
    L4_QUESTION = 4
    MARKS = 5
    TOTAL_MARKS = 6

class QItem(NamedTuple):
    item_type: QItemType
    value: int
    bbox: BBox
    v_index: int


