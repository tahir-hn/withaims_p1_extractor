from datetime import date, time
from typing import Optional

from sqlalchemy import (
    create_engine, Column, Integer, String, Date, Time,
    Text, ForeignKey, text
)
from sqlalchemy.orm import DeclarativeBase, Session, relationship

from scripts.db_helper import get_db_engine

engine = get_db_engine()


# ─────────────────────────────────────────────
# Models
# ─────────────────────────────────────────────
class Base(DeclarativeBase):
    pass


class MockExam(Base):
    __tablename__ = "mock_exam"

    id               = Column(Integer,      primary_key=True, autoincrement=True)
    exam_date        = Column(Date,         nullable=False)
    start_time       = Column(Time,         nullable=False)
    paper_name       = Column(String(255),  nullable=False)
    duration_minutes = Column(Integer,      nullable=False)
    total_marks      = Column(Integer,      nullable=False)
    instructions     = Column(Text,         nullable=True)
    closed           = Column(Integer,      nullable=False)

    questions = relationship(
        "MockExamQuestion",
        back_populates="mock_exam",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<MockExam id={self.id} paper='{self.paper_name}'>"


class MockExamQuestion(Base):
    __tablename__ = "mock_exam_questions"

    mock_exam_id   = Column(Integer, ForeignKey("mock_exam.id", ondelete="CASCADE"), primary_key=True)
    past_exam_id   = Column(String(255), nullable=False, primary_key=True)
    past_q_no      = Column(Integer, nullable=False, primary_key=True)
    mock_exam_q_no = Column(Integer, nullable=False)

    mock_exam = relationship("MockExam", back_populates="questions")

    def __repr__(self) -> str:
        return (
            f"<MockExamQuestion mock_exam_id={self.mock_exam_id} "
            f"mock_q={self.mock_exam_q_no}>"
        )



# ─────────────────────────────────────────────
# Table management
# ─────────────────────────────────────────────
def create_tables() -> None:
    Base.metadata.create_all(engine)


def clear_tables() -> None:
    with Session(engine) as session:
        session.execute(text("DELETE FROM mock_exam_questions"))
        session.execute(text("DELETE FROM mock_exam"))
        session.commit()

def drop_tables() -> None:
    Base.metadata.drop_all(engine)


# ─────────────────────────────────────────────
# CRUD – MockExam
# ─────────────────────────────────────────────
def crud_add_mock_exam(
        exam_date: date,
        start_time: time,
        paper_name: str,
        duration_minutes: int,
        total_marks: int,
        instructions: Optional[str] = None,
) -> MockExam:
    with Session(engine) as session:
        exam = MockExam(
            exam_date=exam_date,
            start_time=start_time,
            paper_name=paper_name,
            duration_minutes=duration_minutes,
            total_marks=total_marks,
            instructions=instructions,
        )
        session.add(exam)
        session.commit()
        session.refresh(exam)
        _ = exam.questions  # eager load before session closes
        session.expunge_all()
        return exam


def crud_remove_mock_exam(exam_id: int) -> bool:
    with Session(engine) as session:
        exam = session.get(MockExam, exam_id)
        if exam is None:
            return False
        session.delete(exam)
        session.commit()
        return True


def crud_get_all_mock_exams() -> list[MockExam]:
    with Session(engine) as session:
        exams = session.query(MockExam).all()
        for e in exams:
            _ = e.questions  # eager load
        session.expunge_all()
        return exams


def crud_get_mock_exam(exam_id: int) -> Optional[MockExam]:
    with Session(engine) as session:
        exam = session.get(MockExam, exam_id)
        if exam is None:
            return None
        _ = exam.questions  # eager load
        session.expunge_all()
        return exam

def crud_close_mock_exam(exam_id: int) -> Optional[MockExam]:
    with Session(engine) as session:
        exam = session.get(MockExam, exam_id)
        if exam is None:
            return None

        exam.closed = 1
        session.commit()
        session.refresh(exam)
        _ = exam.questions  # eager load before session closes
        session.expunge_all()
    return exam



# ─────────────────────────────────────────────
# CRUD – MockExamQuestion
# ─────────────────────────────────────────────
def crud_add_question_to_mock_exam(
        mock_exam_id: int,
        past_exam_id: int,
        past_q_no: int,
        mock_exam_q_no: int,
) -> MockExamQuestion:
    with Session(engine) as session:
        q = MockExamQuestion(
            mock_exam_id=mock_exam_id,
            past_exam_id=past_exam_id,
            past_q_no=past_q_no,
            mock_exam_q_no=mock_exam_q_no,
        )
        session.add(q)
        session.commit()
        session.refresh(q)
        session.expunge(q)
        return q


def crud_remove_question_from_mock_exam(
        mock_exam_id: int,
        past_exam_id: int,
        past_q_no: int,
) -> bool:
    with Session(engine) as session:
        q = session.get(MockExamQuestion, (mock_exam_id, past_exam_id, past_q_no))
        if q is None:
            return False
        session.delete(q)
        session.commit()
        return True


def crud_change_mock_question_no(
        mock_exam_id: int,
        past_exam_id: int,
        past_q_no: int,
        new_mock_exam_q_no: int,
) -> Optional[MockExamQuestion]:
    with Session(engine) as session:
        q = session.get(MockExamQuestion, (mock_exam_id, past_exam_id, past_q_no))
        if q is None:
            return None
        q.mock_exam_q_no = new_mock_exam_q_no
        session.commit()
        session.refresh(q)
        session.expunge(q)
        return q
