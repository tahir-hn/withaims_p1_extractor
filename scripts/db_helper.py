import sqlalchemy as db
from sqlalchemy import text, Column, column, delete, select

from scripts.types import BBox

bbox_table_name = "bbox"
bbox_clm_id = 'id'
bbox_clm_exam_id = 'exam_id'
bbox_clm_item_id = 'item_id'
bbox_clm_index = 'index'
bbox_clm_is_ms = 'is_ms'
bbox_clm_x0 = 'x0'
bbox_clm_top = "top"
bbox_clm_x1 = 'x1'
bbox_clm_bottom = "bottom"
bbox_clm_page_no = "page_no"


valid_eq_table_name = "categorized_questions"
valid_eq_clm_exam_id = 'exam_id'
valid_eq_clm_q_no = 'q_no'


def get_db_engine():
    return db.create_engine("sqlite:///exam_info_extractor_database.sqlite")

def get_db_connection():
    return get_db_engine().connect()

def create_bbox_table():
    engine = get_db_engine()
    metadata = db.MetaData()

    mark_scheme_table = db.Table(bbox_table_name, metadata,
                                 db.Column(bbox_clm_id, db.Integer, primary_key=True),
                                 db.Column(bbox_clm_exam_id, db.String(255), nullable=False),
                                 db.Column(bbox_clm_item_id, db.Integer, nullable=False),
                                 db.Column(bbox_clm_index, db.Integer, nullable=False),
                                 db.Column(bbox_clm_is_ms, db.Boolean, nullable=False),
                                 db.Column(bbox_clm_x0, db.Float, nullable=False),
                                 db.Column(bbox_clm_top, db.Float, nullable=False),
                                 db.Column(bbox_clm_x1, db.Float, nullable=False),
                                 db.Column(bbox_clm_bottom, db.Float, nullable=False),
                                 db.Column(bbox_clm_page_no, db.Integer, nullable=False))

    metadata.create_all(engine)

def create_valid_questions_table():
    engine = get_db_engine()
    metadata = db.MetaData()

    db.Table(valid_eq_table_name, metadata,
                                 db.Column(valid_eq_clm_exam_id, db.String(255), primary_key=True),
                                 db.Column(valid_eq_clm_q_no, db.Integer, primary_key=True))

    metadata.create_all(engine)



def clear_bbox_table():
    conn = get_db_connection()
    table = db.Table(bbox_table_name, db.MetaData(), autoload_with=conn)
    query = table.delete()
    conn.execute(query)

    conn.commit()


def add_bbox(exam_id, item_id, index, is_ms, bbox):
    conn = get_db_connection()
    table = db.Table(bbox_table_name, db.MetaData(), autoload_with=conn)

    values = {bbox_clm_exam_id: exam_id,
              bbox_clm_item_id: item_id,
              bbox_clm_index: index,
              bbox_clm_is_ms: is_ms,
              bbox_clm_x0: bbox.x0,
              bbox_clm_top: bbox.top,
              bbox_clm_x1: bbox.x1,
              bbox_clm_bottom: bbox.bottom,
              bbox_clm_page_no: bbox.page_no}

    query = db.insert(table).values(**values)
    conn.execute(query)
    conn.commit()

def delete_bbox_by_exam_id(exam_id, is_ms):
    conn = get_db_connection()
    table = db.Table(bbox_table_name, db.MetaData(), autoload_with=conn)
    query = table.delete().where(table.columns.exam_id==exam_id).where(table.columns.is_ms==is_ms)
    conn.execute(query)
    conn.commit()

def get_qp_item_bbox_list(exam_id, item_id):
    conn = get_db_connection()
    tbl = db.Table(bbox_table_name, db.MetaData(), autoload_with=conn)
    query = (select(column(bbox_clm_index), column(bbox_clm_x0), column(bbox_clm_top),
                    column(bbox_clm_x1), column(bbox_clm_bottom), column(bbox_clm_page_no)).
             where(tbl.columns[bbox_clm_exam_id] == exam_id).
             where(tbl.columns[bbox_clm_item_id] == item_id).
             where(tbl.columns[bbox_clm_is_ms] == False).order_by(tbl.columns[bbox_clm_index]))

    result = conn.execute(query).fetchall()
    bbox_list = []
    for row in result:
        bbox_list.append(BBox(row[1], row[2], row[3], row[4], row[5]))

    return bbox_list


def get_ms_item_bbox(exam_id, item_id):
    conn = get_db_connection()
    tbl = db.Table(bbox_table_name, db.MetaData(), autoload_with=conn)
    query = (select(column(bbox_clm_index), column(bbox_clm_x0), column(bbox_clm_top),
                    column(bbox_clm_x1), column(bbox_clm_bottom), column(bbox_clm_page_no)).
             where(tbl.columns[bbox_clm_exam_id] == exam_id).
             where(tbl.columns[bbox_clm_item_id] == item_id).
             where(tbl.columns[bbox_clm_is_ms] == True))
    result = conn.execute(query).fetchall()

    if len(result) == 0:
        return None

    row = result[0]
    return BBox(row[1], row[2], row[3], row[4], row[5])

def get_valid_exam_questions(exam_id):
    conn = get_db_connection()
    tbl = db.Table(valid_eq_table_name, db.MetaData(), autoload_with=conn)
    query = (select(column(valid_eq_clm_q_no)).
             where(tbl.columns[valid_eq_clm_exam_id] == exam_id))
    result = conn.execute(query).fetchall()
    questions_list = []
    for row in result:
        questions_list.append(row[0])
    return questions_list