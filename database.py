import os
import json
from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, Time, Table, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

# SQLite database connection
DATABASE_URL = "sqlite:///timetable.db"

# Create database engine for SQLite setup
engine = create_engine(
    DATABASE_URL,
    connect_args={'check_same_thread': False}  # Needed for SQLite
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Student-Course enrollment association table
student_course_enrollment = Table(
    'student_course_enrollment',
    Base.metadata,
    Column('student_id', String, ForeignKey('students.student_id')),
    Column('course_id', String, ForeignKey('courses.course_id'))
)

class TeacherModel(Base):
    __tablename__ = "teachers"

    id = Column(Integer, primary_key=True, index=True)
    teacher_id = Column(String, unique=True, index=True)
    name = Column(String)
    courses = relationship("CourseModel", back_populates="teacher")

class CourseModel(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(String, unique=True, index=True)
    name = Column(String)
    teacher_id = Column(String, ForeignKey("teachers.teacher_id"))
    teacher = relationship("TeacherModel", back_populates="courses")
    schedules = relationship("ScheduleModel", back_populates="course")
    enrolled_students = relationship(
        "StudentModel",
        secondary=student_course_enrollment,
        back_populates="enrolled_courses"
    )

class StudentModel(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(String, unique=True, index=True)
    name = Column(String)
    enrolled_courses = relationship(
        "CourseModel",
        secondary=student_course_enrollment,
        back_populates="enrolled_students"
    )

class ScheduleModel(Base):
    __tablename__ = "schedules"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(String, ForeignKey("courses.course_id"))
    room_id = Column(String)
    start_time = Column(Time)
    end_time = Column(Time)
    teacher_id = Column(String, ForeignKey("teachers.teacher_id"))

    course = relationship("CourseModel", back_populates="schedules")


class InstitutionSettingsModel(Base):
    __tablename__ = "institution_settings"
    
    id = Column(Integer, primary_key=True, index=True)
    section = Column(String, index=True)
    key = Column(String, index=True)
    value = Column(Text)  # Use Text for potentially large JSON values
    
    @property
    def parsed_value(self):
        """Parse the value from JSON if possible, otherwise return as-is"""
        try:
            return json.loads(self.value)
        except (json.JSONDecodeError, TypeError):
            return self.value

# Create all tables
Base.metadata.create_all(bind=engine)

def get_db():
    """Get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
