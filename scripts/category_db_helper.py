from enum import IntEnum

from sqlalchemy import text
import sqlalchemy as db
from sqlalchemy import text, Column, column, delete, select
from scripts.db_helper import get_db_engine, get_db_connection

exam_q_table_name = "exam_questions"
exam_q_clm_exam_id = 'exam_id'
exam_q_clm_exam_code = 'exam_code'
exam_q_clm_paper = 'paper'
exam_q_clm_year = 'year'
exam_q_clm_session = 'session'
exam_q_clm_variant = 'variant'
exam_q_clm_q_no = 'q_no'
exam_q_clm_category = 'category'
exam_q_clm_claude_cat = 'calude_cat'
exam_q_clm_chatgpt_cat = 'chatgpt_cat'
exam_q_clm_gemini_cat = 'gemini_cat'

def create_exam_questions_table():
    engine = get_db_engine()
    metadata = db.MetaData()

    exam_q_table = db.Table(exam_q_table_name, metadata,
                            db.Column(exam_q_clm_exam_id, db.String(255), primary_key=True),
                            db.Column(exam_q_clm_q_no, db.Integer, primary_key=True),
                            db.Column(exam_q_clm_exam_code, db.String(255), nullable=True),
                            db.Column(exam_q_clm_paper, db.Integer, nullable=True),
                            db.Column(exam_q_clm_year, db.Integer, nullable=True),
                            db.Column(exam_q_clm_session, db.Integer, nullable=True),
                            db.Column(exam_q_clm_variant, db.Integer, nullable=True),
                            db.Column(exam_q_clm_claude_cat, db.Integer, nullable=True),
                            db.Column(exam_q_clm_chatgpt_cat, db.Integer, nullable=True),
                            db.Column(exam_q_clm_gemini_cat, db.Integer, nullable=True),
                            db.Column(exam_q_clm_category, db.Integer, nullable=True))

    metadata.create_all(engine)



def add_question_category(exam_id, q_no, exam_code, paper, year, session, variant, category):
    conn = get_db_connection()
    table = db.Table(exam_q_table_name, db.MetaData(), autoload_with=conn)

    values = {exam_q_clm_exam_id: exam_id,
              exam_q_clm_q_no: q_no,
              exam_q_clm_exam_code: exam_code,
              exam_q_clm_paper: paper,
              exam_q_clm_year: year,
              exam_q_clm_session: session,
              exam_q_clm_variant: variant,
              exam_q_clm_category: category}

    query = db.insert(table).values(**values)
    conn.execute(query)
    conn.commit()


def get_question_category(exam_id, q_no):
    conn = get_db_connection()
    tbl = db.Table(exam_q_table_name, db.MetaData(), autoload_with=conn)
    query = (select(column(exam_q_clm_category)).
             where(tbl.columns[exam_q_clm_exam_id] == exam_id).
             where(tbl.columns[exam_q_clm_q_no] == q_no))

    result = conn.execute(query).fetchall()
    return result[0][0] if len(result) > 0 else -1


def update_ai_categories_info(exam_id, q_no, claude_category_no, chatgpt_category_no, gemini_category_no):
    conn = get_db_connection()
    update_sql = text(f"""
    UPDATE {exam_q_table_name}
    SET {exam_q_clm_claude_cat} = :claude_category_no, {exam_q_clm_chatgpt_cat} = :chatgpt_category_no, {exam_q_clm_gemini_cat} = :gemini_category_no
    WHERE exam_id = :exam_id AND q_no = :q_no
""")

    result = conn.execute(update_sql, {"exam_id": exam_id, "q_no": q_no, "claude_category_no": claude_category_no, "chatgpt_category_no": chatgpt_category_no, "gemini_category_no": gemini_category_no})
    conn.commit()
    return result.rowcount

def update_question_category(exam_id, q_no, category):
    conn = get_db_connection()
    update_sql = text(f"""
    UPDATE {exam_q_table_name}
    SET {exam_q_clm_category} = :category
    WHERE exam_id = :exam_id AND q_no = :q_no
""")

    result = conn.execute(update_sql, {"exam_id": exam_id, "q_no": q_no, "category": category})
    conn.commit()
    return result.rowcount


def get_next_n_questions(exam_code, ai_category, n):
    # claude, chatgpt, gemini
    # ALL_MATCH = 0, CLAUDE_CHATGPT = 1, CLAUDE_GEMINI = 2, CHATGPT_GEMINI = 3, NON_MATCH = 4
    ai_category_map = {
        4: f""" {exam_q_clm_claude_cat} != {exam_q_clm_chatgpt_cat} AND {exam_q_clm_claude_cat} != {exam_q_clm_gemini_cat} AND {exam_q_clm_chatgpt_cat} != {exam_q_clm_gemini_cat} """,
        3: f""" {exam_q_clm_claude_cat} != {exam_q_clm_chatgpt_cat} AND {exam_q_clm_chatgpt_cat} = {exam_q_clm_gemini_cat} ORDER BY {exam_q_clm_gemini_cat} """,
        2: f""" {exam_q_clm_claude_cat} != {exam_q_clm_chatgpt_cat} AND {exam_q_clm_claude_cat} = {exam_q_clm_gemini_cat} ORDER BY {exam_q_clm_gemini_cat} """,
        1: f""" {exam_q_clm_claude_cat} = {exam_q_clm_chatgpt_cat} AND {exam_q_clm_claude_cat} != {exam_q_clm_gemini_cat} ORDER BY {exam_q_clm_claude_cat} """,
        0: f""" {exam_q_clm_claude_cat} = {exam_q_clm_chatgpt_cat} AND {exam_q_clm_claude_cat} = {exam_q_clm_gemini_cat} ORDER BY {exam_q_clm_gemini_cat} """
    }

    conn = get_db_connection()
    select_sql = text(f"""
    SELECT {exam_q_clm_exam_id}, {exam_q_clm_q_no}, {exam_q_clm_claude_cat}, {exam_q_clm_chatgpt_cat} , {exam_q_clm_gemini_cat}
    FROM {exam_q_table_name}
    WHERE {exam_q_clm_exam_id} like :exam_code AND {exam_q_clm_category} IS NULL AND {ai_category_map[ai_category]} LIMIT :n
""")

    result = conn.execute(select_sql, {"exam_code": "{}%".format(exam_code), "n": n})
    questions_list = []

    for row in result:
        questions_list.append({"id": "{}{}".format(row[0],row[1]) ,"exam_id": row[0],"q_no": row[1], "claude_cat": row[2],"chatgpt_cat": row[3],"gemini_cat": row[4]})

    return questions_list

