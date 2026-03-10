from enum import IntEnum

from sqlalchemy import text
import sqlalchemy as db
from sqlalchemy import text, Column, column, delete, select
from scripts.db_helper import get_db_engine, get_db_connection

categorized_q_table_name = "categorized_questions"
categorized_q_clm_exam_id = 'exam_id'
categorized_q_clm_q_no = 'q_no'
categorized_q_clm_category = 'category'
categorized_q_clm_difficulty_level = 'difficulty_level'
categorized_q_clm_total_marks = 'total_marks'

def create_exam_questions_table():
    engine = get_db_engine()
    metadata = db.MetaData()

    exam_q_table = db.Table(categorized_q_table_name, metadata,
                            db.Column(categorized_q_clm_exam_id, db.String(255), primary_key=True),
                            db.Column(categorized_q_clm_q_no, db.Integer, primary_key=True),
                            db.Column(categorized_q_clm_difficulty_level, db.Integer, default=1),
                            db.Column(categorized_q_clm_category, db.Integer, default=0))

    metadata.create_all(engine)


def add_question_category(exam_id, q_no, category):
    conn = get_db_connection()
    table = db.Table(categorized_q_table_name, db.MetaData(), autoload_with=conn)

    values = {categorized_q_clm_exam_id: exam_id,
              categorized_q_clm_q_no: q_no,
              categorized_q_clm_category: category}

    query = db.insert(table).values(**values)
    conn.execute(query)
    conn.commit()


def get_question_category(exam_id, q_no):
    conn = get_db_connection()
    tbl = db.Table(categorized_q_table_name, db.MetaData(), autoload_with=conn)
    query = (select(column(categorized_q_clm_category)).
             where(tbl.columns[categorized_q_clm_exam_id] == exam_id).
             where(tbl.columns[categorized_q_clm_q_no] == q_no))

    result = conn.execute(query).fetchall()
    return result[0][0] if len(result) > 0 else -1


def update_question_category(exam_id, q_no, category):
    conn = get_db_connection()
    update_sql = text(f"""
    UPDATE {categorized_q_table_name}
    SET {categorized_q_clm_category} = :category
    WHERE exam_id = :exam_id AND q_no = :q_no
""")

    result = conn.execute(update_sql, {"exam_id": exam_id, "q_no": q_no, "category": category})
    conn.commit()
    return result.rowcount


def get_next_n_questions(exam_code, category, n):
    conn = get_db_connection()
    select_sql = text(f"""
    SELECT {categorized_q_clm_exam_id}, {categorized_q_clm_q_no}, {categorized_q_clm_category}, {categorized_q_clm_total_marks}
    FROM {categorized_q_table_name}
    WHERE {categorized_q_clm_exam_id} like :exam_code AND {categorized_q_clm_category} = :category order by {categorized_q_clm_exam_id} desc LIMIT :n
""")

    result = conn.execute(select_sql, {"exam_code": "{}%".format(exam_code), "category":category, "n": n})
    questions_list = []

    for row in result:
        questions_list.append({"id": "{}{}".format(row[0],row[1]) ,"exam_id": row[0],"q_no": row[1], "category": row[2], "total_marks": row[3]})

    return questions_list

