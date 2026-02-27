import sqlalchemy as db
from math import floor
from sqlalchemy import text, Column, column, delete, select

from scripts.db_helper import get_db_engine, get_db_connection, add_bbox, get_ms_item_bbox, delete_bbox_by_exam_id
from scripts.q_id_helper import ExamIdInfo
from scripts.types import MSSubQuestion, MSQuestion, MSExamInfo, BBox


ms_exam_table_name = "ms_exams"
ms_exam_clm_exam_id ='exam_id'
ms_exam_clm_exam_code ='exam_code'
ms_exam_clm_paper ='paper'
ms_exam_clm_year ='year'
ms_exam_clm_session ='session'
ms_exam_clm_variant ='variant'
ms_exam_clm_max_marks = 'maximum_marks'
ms_exam_clm_total_marks = 'total_marks'

ms_questions_table_name = "ms_questions"
ms_question_clm_id = 'id'
ms_question_clm_q_no = "q_no"
ms_question_clm_exam_id = "exam_id"
ms_question_clm_total_marks = "total_marks"

ms_item_table_name = "ms_items"
ms_item_clm_id = 'id'
ms_item_clm_q_id = 'q_id'
ms_item_clm_eq_id = "eq_id"
ms_item_clm_q_no = "q_no"
ms_item_clm_exam_id = 'exam_id'
ms_item_clm_marks = "marks"



def create_ms_tables():
    engine = get_db_engine()
    metadata = db.MetaData()

    mark_scheme_table = db.Table(ms_exam_table_name, metadata,
                                 db.Column(ms_exam_clm_exam_id, db.String(255), primary_key=True),
                                 db.Column(ms_exam_clm_exam_code, db.String(255), nullable=False),
                                 db.Column(ms_exam_clm_paper, db.Integer, nullable=False),
                                 db.Column(ms_exam_clm_year, db.Integer, nullable=False),
                                 db.Column(ms_exam_clm_session, db.Integer, nullable=False),
                                 db.Column(ms_exam_clm_variant, db.Integer, nullable=False),
                                 db.Column(ms_exam_clm_max_marks, db.Integer, default=0),
                                 db.Column(ms_exam_clm_total_marks, db.Integer, default=0))
    ms_questions_table = db.Table(ms_questions_table_name, metadata,
                                    db.Column(ms_question_clm_id, db.Integer,primary_key=True),
                                 db.Column(ms_question_clm_q_no, db.Integer, nullable=False),
                                 db.Column(ms_question_clm_exam_id, db.String(255), nullable=False),
                                 db.Column(ms_question_clm_total_marks, db.Integer, default=0))
    ms_item_clm_table = db.Table(ms_item_table_name, metadata,
                                 db.Column(ms_item_clm_id, db.Integer, primary_key=True),
                                 db.Column(ms_item_clm_exam_id, db.String(255), primary_key=True),
                                 db.Column(ms_item_clm_q_id, db.String(255), nullable=False),
                                 db.Column(ms_item_clm_eq_id, db.String(255), nullable=False),
                                 db.Column(ms_item_clm_q_no, db.Integer, nullable=False),
                                 db.Column(ms_item_clm_marks, db.Integer, nullable=False))
    metadata.create_all(engine)




def clear_ms_tables():
    conn = get_db_connection()
    table = db.Table(ms_exam_table_name, db.MetaData(), autoload_with=conn)
    query = table.delete()
    conn.execute(query)

    table = db.Table(ms_questions_table_name, db.MetaData(), autoload_with=conn)
    query = table.delete()
    conn.execute(query)

    table = db.Table(ms_item_table_name, db.MetaData(), autoload_with=conn)
    query = table.delete()
    conn.execute(query)

    conn.commit()

def delete_ms_exam(exam_id):
    conn = get_db_connection()
    table = db.Table(ms_exam_table_name, db.MetaData(), autoload_with=conn)
    query = table.delete().where(table.columns.exam_id==exam_id)
    conn.execute(query)
    conn.commit()

    table = db.Table(ms_questions_table_name, db.MetaData(), autoload_with=conn)
    query = table.delete().where(table.columns.exam_id==exam_id)
    conn.execute(query)
    conn.commit()

    table = db.Table(ms_item_table_name, db.MetaData(), autoload_with=conn)
    query = table.delete().where(table.columns.exam_id==exam_id)
    conn.execute(query)
    conn.commit()

    delete_bbox_by_exam_id(exam_id, True)


def add_ms_exam(exam_id_info : ExamIdInfo, maximum_marks, total_marks):
    conn = get_db_connection()
    table = db.Table(ms_exam_table_name, db.MetaData(), autoload_with=conn)
    values = {ms_exam_clm_exam_id: exam_id_info.exam_id,
              ms_exam_clm_exam_code: exam_id_info.exam_code,
              ms_exam_clm_paper: exam_id_info.paper,
              ms_exam_clm_year: exam_id_info.year,
              ms_exam_clm_session: exam_id_info.session,
              ms_exam_clm_variant: exam_id_info.variant,
              ms_exam_clm_max_marks: maximum_marks,
              ms_exam_clm_total_marks: total_marks}

    query = db.insert(table).values(**values)
    conn.execute(query)
    conn.commit()

def add_ms_exam_question( q_no, exam_id, total_marks):
    conn = get_db_connection()
    table = db.Table(ms_questions_table_name, db.MetaData(), autoload_with=conn)

    values = {ms_question_clm_q_no: q_no,
              ms_question_clm_exam_id: exam_id,
              ms_question_clm_total_marks: total_marks}

    query = db.insert(table).values(**values)
    conn.execute(query)
    conn.commit()

def add_ms_item(q_id, q_no , exam_id, marks, bbox):
    conn = get_db_connection()
    table = db.Table(ms_item_table_name, db.MetaData(), autoload_with=conn)
    item_id =  floor((bbox.page_no*1000) + bbox.top)

    add_bbox( exam_id, item_id, 0, True, bbox)

    values = {ms_item_clm_id: item_id,
              ms_item_clm_q_id: q_id,
              ms_item_clm_eq_id: q_id,
              ms_item_clm_q_no: q_no,
              ms_item_clm_exam_id: exam_id,
              ms_item_clm_marks: marks}

    query = db.insert(table).values(**values)
    conn.execute(query)
    conn.commit()

def get_ms_exam_info(exam_id):
    conn = get_db_connection()
    tbl = db.Table(ms_exam_table_name, db.MetaData(), autoload_with=conn)
    query = select( column(ms_exam_clm_exam_id), column(ms_exam_clm_max_marks), column(ms_exam_clm_total_marks)).where(tbl.columns[ms_exam_clm_exam_id]==exam_id)
    result = conn.execute(query).fetchall()
    if len(result) != 1:
        raise Exception("No exam info found in db for {}".format(exam_id))

    ms_exam_info = MSExamInfo(result[0][0], result[0][1], result[0][2], [])

    table = db.Table(ms_questions_table_name, db.MetaData(), autoload_with=conn)
    query = select( column(ms_question_clm_q_no), column(ms_question_clm_total_marks)).where(table.columns[ms_question_clm_exam_id]==exam_id)
    result = conn.execute(query).fetchall()
    for row in result:
        q_no = row[0]

        ms_question = MSQuestion(q_no)
        ms_question.marks = row[1]
        ms_question.sub_questions = []
        ms_exam_info.questions_list.append(ms_question)

    table = db.Table(ms_item_table_name, db.MetaData(), autoload_with=conn)
    query = (select( column(ms_item_clm_id), column(ms_item_clm_q_id), column(ms_item_clm_q_no), column(ms_item_clm_marks)).
             where(table.columns[ms_item_clm_exam_id] == exam_id))
    result = conn.execute(query).fetchall()
    for row in result:
        ms_item_id = row[1]
        q_no = row[2]
        marks = row[3]

        bbox = get_ms_item_bbox(exam_id, row[0])
        ms_item = MSSubQuestion(ms_item_id, marks, bbox)
        ms_item_question =  [q for q in ms_exam_info.questions_list if q.q_no == q_no]
        if not ms_item_question:
            raise Exception("No question found in db for {}.{} in ms_item {}".format(exam_id, ms_item_id, q_no))
        ms_item_question[0].sub_questions.append(ms_item)

    return ms_exam_info
