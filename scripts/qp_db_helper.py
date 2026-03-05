from math import floor

import sqlalchemy as db
from sqlalchemy import text, Column, column, delete, select

from scripts.db_helper import add_bbox, get_qp_item_bbox_list, delete_bbox_by_exam_id
from scripts.q_id_helper import ExamIdInfo
from scripts.types import MSSubQuestion, MSQuestion, MSExamInfo, BBox, QPExamInfo, QPQuestion, QPSubQuestion

qp_exam_table_name = "qp_exams"
qp_exam_clm_exam_id = 'exam_id'
qp_exam_clm_exam_code = 'exam_code'
qp_exam_clm_paper = 'paper'
qp_exam_clm_year = 'year'
qp_exam_clm_session = 'session'
qp_exam_clm_variant = 'variant'
qp_exam_clm_max_marks = 'maximum_marks'
qp_exam_clm_total_marks = 'total_marks'
qp_exam_clm_duration_hours = 'duration_hours'
qp_exam_clm_duration_minutes = 'duration_minutes'
qp_exam_clm_marks_listed = 'marks_listed'
qp_exam_clm_page_width = 'page_width'
qp_exam_clm_page_height = 'page_height'
qp_exam_clm_margin_x0 = 'margin_x0'
qp_exam_clm_margin_top = 'margin_top'
qp_exam_clm_margin_x1 = 'margin_x1'
qp_exam_clm_margin_bottom = 'margin_bottom'

qp_questions_table_name = "qp_questions"
qp_question_clm_q_no = "q_no"
qp_question_clm_exam_id = "exam_id"
qp_question_clm_maximum_marks = "maximum_marks"
qp_question_clm_total_marks = "total_marks"

qp_sub_q_table_name = "qp_sub_questions"
qp_sub_q_clm_id = 'id'
qp_sub_q_clm_q_id = 'q_id'
qp_sub_q_clm_q_no = "q_no"
qp_sub_q_clm_exam_id = 'exam_id'
qp_sub_q_clm_eq_id = "eq_id"
qp_sub_q_clm_marks = "marks"


def get_db_engine():
    return db.create_engine("sqlite:///exam_info_extractor_database.sqlite")


def get_db_connection():
    return get_db_engine().connect()


def create_db_tables():
    engine = get_db_engine()
    metadata = db.MetaData()

    qp_exam_table = db.Table(qp_exam_table_name, metadata,
                             db.Column(qp_exam_clm_exam_id, db.String(255), primary_key=True),
                             db.Column(qp_exam_clm_exam_code, db.String(255), nullable=False),
                             db.Column(qp_exam_clm_paper, db.Integer, nullable=False),
                             db.Column(qp_exam_clm_year, db.Integer, nullable=False),
                             db.Column(qp_exam_clm_session, db.Integer, nullable=False),
                             db.Column(qp_exam_clm_variant, db.Integer, nullable=False),
                             db.Column(qp_exam_clm_max_marks, db.Integer, nullable=False),
                             db.Column(qp_exam_clm_total_marks, db.Integer, nullable=False),
                             db.Column(qp_exam_clm_duration_hours, db.Integer, nullable=False),
                             db.Column(qp_exam_clm_duration_minutes, db.Integer, nullable=False),
                             db.Column(qp_exam_clm_marks_listed, db.Boolean, nullable=False),
                             db.Column(qp_exam_clm_page_width, db.Float, nullable=False),
                             db.Column(qp_exam_clm_page_height, db.Float, nullable=False),
                             db.Column(qp_exam_clm_margin_x0, db.Float, nullable=False),
                             db.Column(qp_exam_clm_margin_top, db.Float, nullable=False),
                             db.Column(qp_exam_clm_margin_x1, db.Float, nullable=False),
                             db.Column(qp_exam_clm_margin_bottom, db.Float, nullable=False))

    qp_questions_table = db.Table(qp_questions_table_name, metadata,
                                  db.Column(qp_question_clm_q_no, db.Integer, primary_key=True),
                                  db.Column(qp_question_clm_exam_id, db.String(255), primary_key=True),
                                  db.Column(qp_question_clm_maximum_marks, db.Integer, nullable=False),
                                  db.Column(qp_question_clm_total_marks, db.Integer, nullable=False))

    qp_sub_q_table = db.Table(qp_sub_q_table_name, metadata,
                              db.Column(qp_sub_q_clm_id, db.Integer, primary_key=True),
                              db.Column(qp_sub_q_clm_exam_id, db.String(255), primary_key=True),
                              db.Column(qp_sub_q_clm_q_id, db.String(255), nullable=False),
                              db.Column(qp_sub_q_clm_eq_id, db.String(255), nullable=False),
                              db.Column(qp_sub_q_clm_q_no, db.Integer, nullable=False),
                              db.Column(qp_sub_q_clm_marks, db.Integer, nullable=0))

    metadata.create_all(engine)
    print("yes")


def clear_qp_tables():
    conn = get_db_connection()
    table = db.Table(qp_exam_table_name, db.MetaData(), autoload_with=conn)
    query = table.delete()
    conn.execute(query)

    table = db.Table(qp_questions_table_name, db.MetaData(), autoload_with=conn)
    query = table.delete()
    conn.execute(query)

    table = db.Table(qp_sub_q_table_name, db.MetaData(), autoload_with=conn)
    query = table.delete()
    conn.execute(query)

    conn.commit()


def delete_qp_exam(exam_id):
    conn = get_db_connection()
    table = db.Table(qp_exam_table_name, db.MetaData(), autoload_with=conn)
    query = table.delete().where(table.columns.exam_id == exam_id)
    conn.execute(query)
    conn.commit()

    table = db.Table(qp_questions_table_name, db.MetaData(), autoload_with=conn)
    query = table.delete().where(table.columns.exam_id == exam_id)
    conn.execute(query)
    conn.commit()

    table = db.Table(qp_sub_q_table_name, db.MetaData(), autoload_with=conn)
    query = table.delete().where(table.columns.exam_id == exam_id)
    conn.execute(query)
    conn.commit()

    delete_bbox_by_exam_id(exam_id, False)


def add_qp_exam(exam_info: QPExamInfo, exam_id_info:ExamIdInfo):
    conn = get_db_connection()
    table = db.Table(qp_exam_table_name, db.MetaData(), autoload_with=conn)
    values = {qp_exam_clm_exam_id: exam_id_info.exam_id,
              qp_exam_clm_exam_code: exam_id_info.exam_code,
              qp_exam_clm_paper: exam_id_info.paper,
              qp_exam_clm_year: exam_id_info.year,
              qp_exam_clm_session: exam_id_info.session,
              qp_exam_clm_variant: exam_id_info.variant,
              qp_exam_clm_max_marks: exam_info.maximum_marks,
              qp_exam_clm_total_marks: exam_info.total_marks,
              qp_exam_clm_duration_hours: exam_info.duration_hours,
              qp_exam_clm_duration_minutes: exam_info.duration_minutes,
              qp_exam_clm_marks_listed: exam_info.marks_listed,
              qp_exam_clm_page_width: exam_info.page_width,
              qp_exam_clm_page_height: exam_info.page_height,
              qp_exam_clm_margin_x0: exam_info.margins.x0,
              qp_exam_clm_margin_top: exam_info.margins.top,
              qp_exam_clm_margin_x1: exam_info.margins.x1,
              qp_exam_clm_margin_bottom: exam_info.margins.bottom}

    query = db.insert(table).values(**values)
    conn.execute(query)
    conn.commit()


def add_qp_question(q_no, exam_id, maximum_marks, total_marks):
    conn = get_db_connection()
    table = db.Table(qp_questions_table_name, db.MetaData(), autoload_with=conn)

    values = {
        qp_question_clm_q_no: q_no,
        qp_question_clm_exam_id: exam_id,
        qp_question_clm_maximum_marks: maximum_marks,
        qp_question_clm_total_marks: total_marks}

    query = db.insert(table).values(**values)
    conn.execute(query)
    conn.commit()


def add_qp_sub_question(q_id, q_no, exam_id, marks, bbox_list):
    conn = get_db_connection()
    table = db.Table(qp_sub_q_table_name, db.MetaData(), autoload_with=conn)

    item_id =  floor((bbox_list[0].page_no*1000) + bbox_list[0].top)

    for idx,bbox in enumerate(bbox_list):
        add_bbox( exam_id, item_id, idx, False, bbox)

    values = {qp_sub_q_clm_id: item_id,
              qp_sub_q_clm_q_id: q_id,
              qp_sub_q_clm_eq_id: q_id,
              qp_sub_q_clm_q_no: q_no,
              qp_sub_q_clm_exam_id: exam_id,
              qp_sub_q_clm_marks: marks}

    query = db.insert(table).values(**values)
    conn.execute(query)
    conn.commit()


def get_qp_exam_info(exam_id):
    conn = get_db_connection()
    tbl = db.Table(qp_exam_table_name, db.MetaData(), autoload_with=conn)
    query = (select(column(qp_exam_clm_exam_id), column(qp_exam_clm_max_marks), column(qp_exam_clm_total_marks),
                    column(qp_exam_clm_duration_hours), column(qp_exam_clm_duration_minutes), column(qp_exam_clm_marks_listed),
                   column(qp_exam_clm_page_width), column(qp_exam_clm_page_height), column(qp_exam_clm_margin_x0), column(qp_exam_clm_margin_top), column(qp_exam_clm_margin_x1), column(qp_exam_clm_margin_bottom)).
    where(tbl.columns[qp_exam_clm_exam_id] == exam_id))

    result = conn.execute(query).fetchall()
    if len(result) != 1:
        raise Exception("No exam info found in db for {}".format(exam_id))

    row = result[0]
    qp_exam_info = QPExamInfo(row[0])
    qp_exam_info.maximum_marks = row[1]
    qp_exam_info.total_marks = row[2]
    qp_exam_info.duration_hours = row[3]
    qp_exam_info.duration_minutes = row[4]
    qp_exam_info.marks_listed = row[5]
    qp_exam_info.page_width = row[6]
    qp_exam_info.page_height = row[7]
    qp_exam_info.margins = BBox(row[8], row[9], row[10], row[11], 0)
    qp_exam_info.questions_list = []

    table = db.Table(qp_questions_table_name, db.MetaData(), autoload_with=conn)
    query = select(column(qp_question_clm_q_no), column(qp_question_clm_maximum_marks), column(qp_question_clm_total_marks)).where(
        table.columns[qp_question_clm_exam_id] == exam_id)
    result = conn.execute(query).fetchall()
    for row in result:
        q_no = row[0]
        qp_question = QPQuestion(q_no)
        qp_question.maximum_marks = row[1]
        qp_question.total_marks = row[2]
        qp_question.sub_questions = []
        qp_exam_info.questions_list.append(qp_question)

    table = db.Table(qp_sub_q_table_name, db.MetaData(), autoload_with=conn)
    query = select(column(qp_sub_q_clm_id), column(qp_sub_q_clm_q_id), column(qp_sub_q_clm_q_no), column(qp_sub_q_clm_marks)).where(table.columns[qp_sub_q_clm_exam_id] == exam_id)
    result = conn.execute(query).fetchall()
    for row in result:
        qp_sub_q_id = row[1]
        q_no = row[2]
        marks = row[3]

        bbox_list = get_qp_item_bbox_list(exam_id, row[0])
        ms_item = QPSubQuestion(qp_sub_q_id, marks, bbox_list)
        qp_sub_q_question = [q for q in qp_exam_info.questions_list if q.q_no == q_no]
        if not qp_sub_q_question:
            raise Exception("No question found in db for {}.{} in qp_sub_question {}".format(exam_id, qp_sub_q_id, q_no))

        qp_sub_q_question[0].sub_questions.append(ms_item)
    return qp_exam_info

