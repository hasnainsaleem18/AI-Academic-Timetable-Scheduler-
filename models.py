from dataclasses import dataclass
from typing import List, Set
from datetime import datetime, time

@dataclass
class TimeSlot:
    start_time: time
    end_time: time

    def overlaps(self, other: 'TimeSlot') -> bool:
        return (self.start_time < other.end_time and 
                self.end_time > other.start_time)

@dataclass
class Room:
    room_id: str
    capacity: int = 30

@dataclass
class Teacher:
    teacher_id: str
    name: str
    courses: List[str] = None

    def __post_init__(self):
        self.courses = self.courses or []

    @classmethod
    def from_db(cls, db_teacher):
        """Create Teacher instance from database model"""
        return cls(
            teacher_id=db_teacher.teacher_id,
            name=db_teacher.name,
            courses=[course.course_id for course in db_teacher.courses]
        )

@dataclass
class Course:
    course_id: str
    name: str
    teacher_id: str

    @classmethod
    def from_db(cls, db_course):
        """Create Course instance from database model"""
        return cls(
            course_id=db_course.course_id,
            name=db_course.name,
            teacher_id=db_course.teacher_id
        )

@dataclass
class Student:
    student_id: str
    name: str
    enrolled_courses: List[str] = None

    def __post_init__(self):
        self.enrolled_courses = self.enrolled_courses or []

    @classmethod
    def from_db(cls, db_student):
        """Create Student instance from database model"""
        return cls(
            student_id=db_student.student_id,
            name=db_student.name,
            enrolled_courses=[course.course_id for course in db_student.enrolled_courses]
        )

@dataclass
class Schedule:
    course_id: str
    room_id: str
    time_slot: TimeSlot
    teacher_id: str

    @classmethod
    def from_db(cls, db_schedule):
        """Create Schedule instance from database model"""
        return cls(
            course_id=db_schedule.course_id,
            room_id=db_schedule.room_id,
            time_slot=TimeSlot(db_schedule.start_time, db_schedule.end_time),
            teacher_id=db_schedule.teacher_id
        )

    def __lt__(self, other):
        """Implement less than comparison for sorting"""
        if not isinstance(other, Schedule):
            return NotImplemented
        return (
            self.time_slot.start_time < other.time_slot.start_time or
            (self.time_slot.start_time == other.time_slot.start_time and
             self.course_id < other.course_id)
        )
