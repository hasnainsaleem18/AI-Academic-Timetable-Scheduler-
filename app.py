import streamlit as st
import pandas as pd
from database import get_db, TeacherModel, CourseModel, StudentModel, ScheduleModel
from contextlib import contextmanager
import uuid
from models import Course, Teacher, Student, TimeSlot, Schedule
from scheduler import Scheduler
from genetic_scheduler import GeneticScheduler
from utils import format_time
from excel_processor import (
    process_excel_data, validate_excel_data, get_excel_template
)
from pdf_generator import generate_schedule_pdf
from institution_settings import show_institution_settings
from config import get_config_value, load_config, set_config_value
import random
from sqlalchemy import text

@contextmanager
def get_db_context():
    db = next(get_db())
    try:
        yield db
    finally:
        db.close()

def set_custom_style():
    """Set custom CSS for responsive design"""
    st.markdown("""
        <style>
        /* Responsive container styles */
        .main .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
            padding-left: 1rem;
            padding-right: 1rem;
        }

        /* Responsive table styles */
        .dataframe {
            width: 100% !important;
            font-size: clamp(0.7rem, 1.5vw, 1rem);
        }

        /* Responsive metrics */
        [data-testid="stMetricValue"] {
            font-size: clamp(1.2rem, 2vw, 1.5rem);
        }

        /* Responsive headings */
        .main h1 {
            font-size: clamp(1.8rem, 2.5vw, 2.5rem);
        }
        .main h2 {
            font-size: clamp(1.5rem, 2vw, 2rem);
        }
        .main h3 {
            font-size: clamp(1.2rem, 1.8vw, 1.8rem);
        }

        /* Responsive buttons */
        .stButton > button {
            width: 100%;
            min-height: 2.5rem;
        }

        /* Responsive sidebar */
        .css-1d391kg {
            padding: 1rem;
        }

        /* Responsive form inputs */
        .stTextInput > div > div > input {
            font-size: clamp(0.8rem, 1.5vw, 1rem);
        }

        /* Custom grid system */
        .custom-grid {
            display: grid;
            gap: 1rem;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
        }

        /* Schedule Stats Styles */
        .schedule-stats {
            display: flex;
            justify-content: space-around;
            margin-bottom: 1rem;
        }

        .stat-box {
            text-align: center;
            padding: 1rem;
            border: 1px solid #ddd;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
        }

        .stat-box h4 {
            margin-bottom: 0.5rem;
        }

        .stat-box h2 {
            font-size: 1.5rem;
            margin-top: 0.5rem;
        }
        </style>
    """, unsafe_allow_html=True)

def init_session_state():
    """Initialize session state variables"""
    defaults = {
        'db_initialized': True,
        'current_view': 'general',
        'scheduling_algorithm': 'Constraint Satisfaction (CSP)',
        'show_enrollment_details': False,
        'current_schedule': None,
        'last_generated_schedule': None,
        'config': None,
        'scheduling_settings': {},  # Added to fix session state initialization error
        'pdf_settings': {}   # Added to ensure PDF settings are initialized
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

def display_schedule(schedule_data, title="Current Schedule", view_type="general", entity_id=None):
    """Display schedule in a formatted way with responsive design"""
    st.subheader(title)
    if not schedule_data:
        st.info("No schedule available.")
        return

    # Create DataFrame for schedule display
    schedule_rows = []
    for slot in schedule_data:
        schedule_rows.append({
            "Time": f"{format_time(slot.time_slot.start_time)} - {format_time(slot.time_slot.end_time)}",
            "Course": slot.course_id,
            "Room": slot.room_id,
            "Teacher": slot.teacher_id
        })

    if schedule_rows:
        # Add filter options based on view type
        view_options = ["General View", "Teacher View", "Student View"]
        selected_view = st.radio("Select View", view_options, horizontal=True)

        # Initialize filtered data with all rows
        filtered_data = schedule_rows
        entity_name = None

        with get_db_context() as db:
            # Filter data based on view type
            if selected_view == "Teacher View":
                # Show teacher selection
                teachers = db.query(TeacherModel).all()
                teacher_options = [(t.teacher_id, f"{t.name} ({t.teacher_id})") for t in teachers]

                if teacher_options:
                    selected_teacher = st.selectbox(
                        "Select Teacher", 
                        [t[0] for t in teacher_options],
                        format_func=lambda x: next((t[1] for t in teacher_options if t[0] == x), x)
                    )

                    # Filter schedule for selected teacher
                    filtered_data = [row for row in schedule_rows if row["Teacher"] == selected_teacher]
                    teacher = next((t for t in teachers if t.teacher_id == selected_teacher), None)
                    if teacher:
                        entity_name = teacher.name
                else:
                    st.warning("No teachers available in the database.")

            elif selected_view == "Student View":
                # Show student selection
                students = db.query(StudentModel).all()
                student_options = [(s.student_id, f"{s.name} ({s.student_id})") for s in students]

                if student_options:
                    selected_student = st.selectbox(
                        "Select Student", 
                        [s[0] for s in student_options],
                        format_func=lambda x: next((s[1] for s in student_options if s[0] == x), x)
                    )

                    # Get student enrolled courses
                    student = db.query(StudentModel).filter(StudentModel.student_id == selected_student).first()
                    if student:
                        entity_name = student.name
                        enrolled_courses = [course.course_id for course in student.enrolled_courses]
                        # Filter schedule for courses the student is enrolled in
                        filtered_data = [row for row in schedule_rows if row["Course"] in enrolled_courses]
                else:
                    st.warning("No students available in the database.")

        # Display the filtered schedule
        df = pd.DataFrame(filtered_data)
        if not df.empty:
            # Add schedule statistics
            st.markdown("""
                <div class="schedule-stats">
                    <div class="stat-box">
                        <h4>Total Classes</h4>
                        <h2>{}</h2>
                    </div>
                    <div class="stat-box">
                        <h4>Rooms Used</h4>
                        <h2>{}</h2>
                    </div>
                    <div class="stat-box">
                        <h4>Time Slots</h4>
                        <h2>{}</h2>
                    </div>
                </div>
            """.format(
                len(df),
                df['Room'].nunique(),
                df['Time'].nunique()
            ), unsafe_allow_html=True)

            # Enhanced dataframe display
            st.markdown('<div style="margin: 1rem 0; padding: 1rem; background-color: white; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">', unsafe_allow_html=True)
            st.dataframe(
                df.sort_values(["Time", "Room"]),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Time": st.column_config.TextColumn("Time Slot", width="medium"),
                    "Course": st.column_config.TextColumn("Course", width="medium"),
                    "Room": st.column_config.TextColumn("Room", width="small"),
                    "Teacher": st.column_config.TextColumn("Teacher", width="medium")
                }
            )
            st.markdown('</div>', unsafe_allow_html=True)

            # Add highlight for conflicts based on view type
            if selected_view == "Student View" and len(filtered_data) > 1:
                # Check for time conflicts
                time_slots = {}
                conflicts = []

                for i, row in enumerate(filtered_data):
                    time_key = row["Time"]
                    if time_key in time_slots:
                        conflicts.append((time_key, row["Course"], filtered_data[time_slots[time_key]]["Course"]))
                    else:
                        time_slots[time_key] = i

                if conflicts:
                    st.error("⚠️ Schedule Conflicts Detected:")
                    for conflict in conflicts:
                        st.error(f"Time: {conflict[0]} - Courses: {conflict[1]} and {conflict[2]}")

            # PDF Export section
            st.markdown("### Export Schedule")

            # Create columns for different PDF options
            pdf_cols = st.columns(3)

            with pdf_cols[0]:
                # General view PDF
                if st.button("Download General PDF"):
                    try:
                        # For general view, include all entries
                        success, pdf_path = generate_schedule_pdf(
                            schedule_rows,  # Use all schedule rows 
                            filename="general_schedule.pdf", 
                            view_type="general"
                        )

                        if success and pdf_path:
                            with open(pdf_path, "rb") as pdf_file:
                                st.download_button(
                                    label="Download General Schedule",
                                    data=pdf_file,
                                    file_name="general_schedule.pdf",
                                    mime="application/pdf"
                                )
                        else:
                            st.error("Error generating general PDF")
                    except Exception as e:
                        st.error(f"Error: {str(e)}")

            with pdf_cols[1]:
                # Teacher-specific PDF
                if selected_view == "Teacher View" and entity_name:
                    if st.button("Download Teacher PDF"):
                        try:
                            success, pdf_path = generate_schedule_pdf(
                                filtered_data, 
                                filename=f"teacher_schedule_{selected_teacher}.pdf", 
                                view_type="teacher", 
                                entity_name=entity_name
                            )

                            if success and pdf_path:
                                with open(pdf_path, "rb") as pdf_file:
                                    st.download_button(
                                        label="Download Teacher Schedule",
                                        data=pdf_file,
                                        file_name=f"teacher_schedule_{selected_teacher}.pdf",
                                        mime="application/pdf"
                                    )
                            else:
                                st.error("Error generating teacher PDF")
                        except Exception as e:
                            st.error(f"Error: {str(e)}")
                else:
                    # If not in teacher view, show disabled button with info
                    st.button("Download Teacher PDF", disabled=True)
                    st.caption("Select 'Teacher View' first")

            with pdf_cols[2]:
                # Student-specific PDF
                if selected_view == "Student View" and entity_name:
                    if st.button("Download Student PDF"):
                        try:
                            success, pdf_path = generate_schedule_pdf(
                                filtered_data, 
                                filename=f"student_schedule_{selected_student}.pdf", 
                                view_type="student", 
                                entity_name=entity_name
                            )

                            if success and pdf_path:
                                with open(pdf_path, "rb") as pdf_file:
                                    st.download_button(
                                        label="Download Student Schedule",
                                        data=pdf_file,
                                        file_name=f"student_schedule_{selected_student}.pdf",
                                        mime="application/pdf"
                                    )
                            else:
                                st.error("Error generating student PDF")
                        except Exception as e:
                            st.error(f"Error: {str(e)}")
                else:
                    # If not in student view, show disabled button with info
                    st.button("Download Student PDF", disabled=True)
                    st.caption("Select 'Student View' first")

            # Add option to customize PDF appearance
            with st.expander("PDF Customization"):
                st.write("Customize the appearance of your PDF exports")

                # Color scheme options
                st.subheader("Color Scheme")
                header_color = st.color_picker("Header Background Color", "#D9E1F2")
                alternate_row_color = st.color_picker("Alternate Row Color", "#F0F0F0")

                # Save color preferences to session state
                if "pdf_settings" not in st.session_state:
                    st.session_state.pdf_settings = {}

                st.session_state.pdf_settings["header_bg"] = header_color
                st.session_state.pdf_settings["alternate_row"] = alternate_row_color

                # Save the settings
                if st.button("Save PDF Settings"):
                    try:
                        # Update configuration
                        set_config_value("pdf_output", "color_scheme", {
                            "header_bg": header_color,
                            "alternate_row": alternate_row_color
                        })
                        st.success("PDF settings saved!")
                    except Exception as e:
                        st.error(f"Error saving settings: {str(e)}")
        else:
            if selected_view != "General View":
                st.info(f"No schedule entries found for the selected {selected_view.split()[0].lower()}.")
    else:
        st.info("No schedule entries to display.")

def process_uploaded_excel(uploaded_file):
    """Process uploaded Excel file with comprehensive data"""
    try:
        config, teachers, courses, students, rooms = process_excel_data(uploaded_file)

        # Validate data relationships
        errors = validate_excel_data(teachers, courses, students, rooms)
        if errors:
            st.error("Validation errors found:")
            for error in errors:
                st.error(error)
            return False

        # Store configuration in session state
        st.session_state.config = config

        # Save data to database
        with get_db_context() as db:
            # Clear existing data
            db.query(ScheduleModel).delete()
            db.query(StudentModel).delete()
            db.query(CourseModel).delete()
            db.query(TeacherModel).delete()
            db.commit()

            # Add teachers
            for teacher_data in teachers:
                teacher = TeacherModel(
                    teacher_id=teacher_data['teacher_id'],
                    name=teacher_data['name']
                )
                db.add(teacher)
            db.commit()

            # Add courses
            for course_data in courses:
                course = CourseModel(
                    course_id=course_data['course_id'],
                    name=course_data['name'],
                    teacher_id=course_data['teacher_id']
                )
                db.add(course)
            db.commit()

            # Add students with enrollments
            for student_data in students:
                student = StudentModel(
                    student_id=student_data['student_id'],
                    name=student_data['name']
                )
                # Add enrolled courses
                course_list = db.query(CourseModel).filter(
                    CourseModel.course_id.in_(student_data['enrolled_courses'])
                ).all()
                student.enrolled_courses.extend(course_list)
                db.add(student)
            db.commit()

        return True
    except Exception as e:
        st.error(f"Error processing Excel file: {str(e)}")
        return False

def show_data_management():
    """Show data management section with Excel upload and manual data entry"""
    st.header("Data Management")

    # Create tabs for bulk import and manual entry
    tabs = st.tabs(["Bulk Import", "Teachers", "Courses", "Students", "View Data"])

    # Bulk Import Tab
    with tabs[0]:
        st.subheader("Bulk Data Import")

        # Excel template download
        if st.button("Download Excel Template"):
            excel_template = get_excel_template()
            st.download_button(
                label="Click to download template",
                data=excel_template,
                file_name="timetable_template.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

        # Excel file upload
        uploaded_file = st.file_uploader("Upload Comprehensive Excel File", type=["xlsx"])
        if uploaded_file:
            if process_uploaded_excel(uploaded_file):
                st.success("Data imported successfully!")
                st.rerun()

    # Teachers Tab
    with tabs[1]:
        st.subheader("Manage Teachers")

        # Display existing teachers
        with get_db_context() as db:
            teachers = db.query(TeacherModel).all()
            if teachers:
                teacher_df = pd.DataFrame([
                    {"ID": t.teacher_id, "Name": t.name, "Courses": len(t.courses)}
                    for t in teachers
                ])
                st.dataframe(teacher_df, use_container_width=True)
            else:
                st.info("No teachers found in the database.")

        # Form for adding new teacher
        with st.form("add_teacher_form"):
            st.write("Add New Teacher")
            teacher_id = st.text_input("Teacher ID", placeholder="e.g., T001")
            teacher_name = st.text_input("Teacher Name", placeholder="e.g., John Smith")

            submit_button = st.form_submit_button("Add Teacher")
            if submit_button and teacher_id and teacher_name:
                try:
                    with get_db_context() as db:
                        # Check if teacher already exists
                        existing = db.query(TeacherModel).filter(TeacherModel.teacher_id == teacher_id).first()
                        if existing:
                            st.error(f"Teacher with ID {teacher_id} already exists.")
                        else:
                            # Add new teacher
                            new_teacher = TeacherModel(teacher_id=teacher_id, name=teacher_name)
                            db.add(new_teacher)
                            db.commit()
                            st.success(f"Teacher {teacher_name} added successfully!")
                            st.rerun()
                except Exception as e:
                    st.error(f"Error adding teacher: {str(e)}")

    # Courses Tab
    with tabs[2]:
        st.subheader("Manage Courses")

        # Display existing courses
        with get_db_context() as db:
            courses = db.query(CourseModel).all()
            if courses:
                course_df = pd.DataFrame([
                    {"ID": c.course_id, "Name": c.name, "Teacher": c.teacher.name if c.teacher else "None", 
                     "Students": len(c.enrolled_students)}
                    for c in courses
                ])
                st.dataframe(course_df, use_container_width=True)
            else:
                st.info("No courses found in the database.")

        # Form for adding new course
        with st.form("add_course_form"):
            st.write("Add New Course")
            course_id = st.text_input("Course ID", placeholder="e.g., CS101")
            course_name = st.text_input("Course Name", placeholder="e.g., Introduction to Computer Science")

            # Get teacher list for dropdown
            with get_db_context() as db:
                teachers = db.query(TeacherModel).all()
                teacher_options = [t.teacher_id for t in teachers]
                teacher_display = [f"{t.teacher_id} - {t.name}" for t in teachers]

            teacher_id = st.selectbox("Teacher", options=teacher_options, format_func=lambda x: 
                                     next((disp for t, disp in zip(teacher_options, teacher_display) if t == x), x))

            submit_button = st.form_submit_button("Add Course")
            if submit_button and course_id and course_name and teacher_id:
                try:
                    with get_db_context() as db:
                        # Check if course already exists
                        existing = db.query(CourseModel).filter(CourseModel.course_id == course_id).first()
                        if existing:
                            st.error(f"Course with ID {course_id} already exists.")
                        else:
                            # Add new course
                            new_course = CourseModel(
                                course_id=course_id, 
                                name=course_name,
                                teacher_id=teacher_id
                            )
                            db.add(new_course)
                            db.commit()
                            st.success(f"Course {course_name} added successfully!")
                            st.rerun()
                except Exception as e:
                    st.error(f"Error adding course: {str(e)}")

    # Students Tab
    with tabs[3]:
        st.subheader("Manage Students")

        # Display existing students
        with get_db_context() as db:
            students = db.query(StudentModel).all()
            if students:
                student_df = pd.DataFrame([
                    {"ID": s.student_id, "Name": s.name, "Enrolled Courses": len(s.enrolled_courses)}
                    for s in students
                ])
                st.dataframe(student_df, use_container_width=True)
            else:
                st.info("No students found in the database.")

        # Form for adding new student
        with st.form("add_student_form"):
            st.write("Add New Student")
            student_id = st.text_input("Student ID", placeholder="e.g., S0001")
            student_name = st.text_input("Student Name", placeholder="e.g., Jane Doe")

            # Get course list for multi-select
            with get_db_context() as db:
                courses = db.query(CourseModel).all()
                course_options = [c.course_id for c in courses]
                course_display = [f"{c.course_id} - {c.name}" for c in courses]

            enrolled_courses = st.multiselect(
                "Enrolled Courses", 
                options=course_options,
                format_func=lambda x: next((disp for c, disp in zip(course_options, course_display) if c == x), x)
            )

            submit_button = st.form_submit_button("Add Student")
            if submit_button and student_id and student_name:
                try:
                    with get_db_context() as db:
                        # Check if student already exists
                        existing = db.query(StudentModel).filter(StudentModel.student_id == student_id).first()
                        if existing:
                            st.error(f"Student with ID {student_id} already exists.")
                        else:
                            # Add new student
                            new_student = StudentModel(
                                student_id=student_id,
                                name=student_name
                            )

                            # Add course enrollments
                            if enrolled_courses:
                                courses_to_enroll = db.query(CourseModel).filter(
                                    CourseModel.course_id.in_(enrolled_courses)
                                ).all()
                                new_student.enrolled_courses = courses_to_enroll

                            db.add(new_student)
                            db.commit()
                            st.success(f"Student {student_name} added successfully!")
                            st.rerun()
                except Exception as e:
                    st.error(f"Error adding student: {str(e)}")

    # View Data Tab
    with tabs[4]:
        st.subheader("View and Manage Data")

        # Sub-tabs for different data views
        view_tabs = st.tabs(["Teachers", "Courses", "Students", "Enrollments"])

        # Teachers view with edit/delete
        with view_tabs[0]:
            with get_db_context() as db:
                teachers = db.query(TeacherModel).all()
                if not teachers:
                    st.info("No teachers in database")
                else:
                    for teacher in teachers:
                        col1, col2, col3 = st.columns([3, 1, 1])
                        with col1:
                            st.write(f"**{teacher.name}** (ID: {teacher.teacher_id})")
                        with col2:
                            if st.button(f"Edit {teacher.teacher_id}", key=f"edit_{teacher.teacher_id}"):
                                st.session_state.editing_teacher = teacher.teacher_id
                        with col3:
                            if st.button(f"Delete {teacher.teacher_id}", key=f"delete_{teacher.teacher_id}"):
                                # Delete teacher
                                db.delete(teacher)
                                db.commit()
                                st.success(f"Teacher {teacher.name} deleted")
                                st.rerun()

        # Courses view
        with view_tabs[1]:
            with get_db_context() as db:
                courses = db.query(CourseModel).all()
                if not courses:
                    st.info("No courses in database")
                else:
                    for course in courses:
                        col1, col2 = st.columns([5, 1])
                        with col1:
                            teacher_name = course.teacher.name if course.teacher else "No teacher assigned"
                            st.write(f"**{course.name}** (ID: {course.course_id}) - Teacher: {teacher_name}")
                        with col2:
                            if st.button(f"Delete {course.course_id}", key=f"delete_course_{course.course_id}"):
                                # Delete course
                                db.delete(course)
                                db.commit()
                                st.success(f"Course {course.name} deleted")
                                st.rerun()

        # Students view
        with view_tabs[2]:
            with get_db_context() as db:
                students = db.query(StudentModel).all()
                if not students:
                    st.info("No students in database")
                else:
                    for student in students:
                        col1, col2 = st.columns([5, 1])
                        with col1:
                            course_count = len(student.enrolled_courses)
                            st.write(f"**{student.name}** (ID: {student.student_id}) - Enrolled in {course_count} courses")
                        with col2:
                            if st.button(f"Delete {student.student_id}", key=f"delete_student_{student.student_id}"):
                                # Delete student
                                db.delete(student)
                                db.commit()
                                st.success(f"Student {student.name} deleted")
                                st.rerun()

        # Enrollments view - allow managing course enrollments
        with view_tabs[3]:
            st.write("Manage Student Enrollments")

            # Select student
            with get_db_context() as db:
                students = db.query(StudentModel).all()
                student_options = [s.student_id for s in students]
                student_display = [f"{s.student_id} - {s.name}" for s in students]

            if not students:
                st.info("No students available to manage enrollments")
            else:
                selected_student_id = st.selectbox(
                    "Select Student",
                    options=student_options,
                    format_func=lambda x: next((disp for s, disp in zip(student_options, student_display) if s == x), x)
                )

                # Get current enrollments for selected student
                with get_db_context() as db:
                    student = db.query(StudentModel).filter(StudentModel.student_id == selected_student_id).first()
                    if student:
                        current_courses = [c.course_id for c in student.enrolled_courses]

                        # Get all courses for multi-select
                        all_courses = db.query(CourseModel).all()
                        course_options = [c.course_id for c in all_courses]
                        course_display = [f"{c.course_id} - {c.name}" for c in all_courses]

                        # Update enrollments
                        new_courses = st.multiselect(
                            "Update Enrolled Courses",
                            options=course_options,
                            default=current_courses,
                            format_func=lambda x: next((disp for c, disp in zip(course_options, course_display) if c == x), x)
                        )

                        if st.button("Update Enrollments"):
                            try:
                                # Get course objects for new selections
                                courses_to_enroll = db.query(CourseModel).filter(
                                    CourseModel.course_id.in_(new_courses)
                                ).all()

                                # Update student enrollments
                                student.enrolled_courses = courses_to_enroll
                                db.commit()
                                st.success(f"Enrollments updated for {student.name}")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Error updating enrollments: {str(e)}")

def generate_schedule(algorithm_name):
    """Generate schedule using selected algorithm"""
    try:
        with get_db_context() as db:
            courses = db.query(CourseModel).all()
            teachers = {t.teacher_id: Teacher(t.teacher_id, t.name, []) 
                      for t in db.query(TeacherModel).all()}

            if not courses:
                st.error("No courses found. Please add some courses first.")
                return None

            # Get settings from session state and configuration
            max_students = get_config_value("rooms", "max_room_capacity", 60)

            # Get room settings from session state (if available) or configuration
            if "scheduling_settings" in st.session_state and "num_rooms" in st.session_state.scheduling_settings:
                num_rooms = st.session_state.scheduling_settings["num_rooms"]
            else:
                room_types = get_config_value("rooms", "room_types", ["Room-1", "Room-2", "Room-3", "Room-4", "Room-5"])
                num_rooms = len(room_types)

            # Build course objects
            course_objects = []
            for course in courses:
                course_obj = Course.from_db(course)
                course_objects.append(course_obj)
                # Add course to teacher's course list
                if course.teacher_id in teachers:
                    teachers[course.teacher_id].courses.append(course.course_id)

            # Get student course enrollments for conflict detection
            students = {}
            student_course_map = {}
            for student in db.query(StudentModel).all():
                student_obj = Student(student.student_id, student.name)
                enrolled_courses = [course.course_id for course in student.enrolled_courses]
                student_obj.enrolled_courses = enrolled_courses
                students[student.student_id] = student_obj
                student_course_map[student.student_id] = set(enrolled_courses)

            # Create scheduler based on selected algorithm with settings from session state
            if algorithm_name == "Constraint Satisfaction (CSP)":
                scheduler = Scheduler(num_rooms=num_rooms, max_students=max_students)
                # Add student enrollment data for conflict detection
                scheduler.set_student_enrollments(student_course_map)
                schedule = scheduler.generate_schedule(course_objects, teachers)
            else:
                # Get genetic algorithm parameters from session state if available
                population_size = 50
                mutation_rate = 0.1
                student_conflict_weight = 3.0

                if "scheduling_settings" in st.session_state:
                    if "population_size" in st.session_state.scheduling_settings:
                        population_size = st.session_state.scheduling_settings["population_size"]
                    if "mutation_rate" in st.session_state.scheduling_settings:
                        mutation_rate = st.session_state.scheduling_settings["mutation_rate"]
                    if "student_conflict_weight" in st.session_state.scheduling_settings:
                        student_conflict_weight = st.session_state.scheduling_settings["student_conflict_weight"]

                # Create genetic scheduler with dynamic parameters
                scheduler = GeneticScheduler(
                    population_size=population_size, 
                    mutation_rate=mutation_rate,
                    num_rooms=num_rooms,
                    student_conflict_weight=student_conflict_weight
                )
                scheduler.set_student_enrollments(student_course_map)
                schedule = scheduler.generate_schedule(course_objects, teachers)

            # Clean up any previous schedule
            db.query(ScheduleModel).delete()
            db.commit()

            # Save new schedule to database
            if schedule:
                for slot in schedule:
                    db_schedule = ScheduleModel(
                        course_id=slot.course_id,
                        room_id=slot.room_id,
                        start_time=slot.time_slot.start_time,
                        end_time=slot.time_slot.end_time,
                        teacher_id=slot.teacher_id
                    )
                    db.add(db_schedule)
                db.commit()

                st.session_state.last_generated_schedule = schedule
                return schedule
            else:
                st.error("Failed to generate a valid schedule.")
                return None

    except Exception as e:
        st.error(f"Error generating schedule: {str(e)}")
        return None

def delete_schedule():
    """Delete the entire schedule from the database"""
    with get_db_context() as db:
        try:
            # Count schedules before deletion
            count = db.query(ScheduleModel).count()

            # Delete all schedules
            db.query(ScheduleModel).delete()
            db.commit()

            # Reset the session state
            st.session_state.current_schedule = None
            st.session_state.last_generated_schedule = None

            return True, f"Successfully deleted {count} schedule entries."
        except Exception as e:
            db.rollback()
            return False, f"Error deleting schedule: {str(e)}"

def show_schedule_view():
    """Show schedule view interface"""
    st.header("Schedule Viewer")

    # Load schedule from database
    with get_db_context() as db:
        db_schedules = db.query(ScheduleModel).all()
        schedule_items = []

        for db_schedule in db_schedules:
            time_slot = TimeSlot(db_schedule.start_time, db_schedule.end_time)
            schedule_item = Schedule(
                course_id=db_schedule.course_id,
                room_id=db_schedule.room_id,
                time_slot=time_slot,
                teacher_id=db_schedule.teacher_id
            )
            schedule_items.append(schedule_item)

        if schedule_items:
            st.session_state.current_schedule = schedule_items

    # Add delete schedule button at the top if schedule exists
    if st.session_state.current_schedule:
        col1, col2 = st.columns([3, 1])
        with col1:
            st.subheader("Current Timetable")
        with col2:
            delete_button_col, confirm_col = st.columns([1, 1])
            with delete_button_col:
                confirm_delete = st.checkbox("Confirm", key="confirm_delete_timetable")
            with confirm_col:
                if st.button("🗑️ Delete Timetable", type="primary", help="Delete the current schedule", disabled=not confirm_delete):
                    with st.spinner("Deleting timetable..."):
                        success, message = delete_schedule()
                        if success:
                            st.success(message)
                            # Refresh the page to update UI
                            st.rerun()
                        else:
                            st.error(message)

    # Display current schedule if available
    if st.session_state.current_schedule:
        display_schedule(st.session_state.current_schedule)
    else:
        st.info("No schedule has been generated yet.")

        # Sample data stats for empty state
        with get_db_context() as db:
            num_teachers = db.query(TeacherModel).count()
            num_courses = db.query(CourseModel).count()
            num_students = db.query(StudentModel).count()

            if num_teachers > 0 or num_courses > 0 or num_students > 0:
                st.subheader("Database Stats")
                cols = st.columns(3)
                with cols[0]:
                    st.metric("Teachers", num_teachers)
                with cols[1]:
                    st.metric("Courses", num_courses)
                with cols[2]:
                    st.metric("Students", num_students)

                st.markdown("---")
                st.subheader("Generate a schedule")

                # Add schedule generation options
                algorithm_options = [
                    "Constraint Satisfaction (CSP)",
                    "Genetic Algorithm"
                ]
                selected_algorithm = st.selectbox(
                    "Select scheduling algorithm",
                    algorithm_options
                )

                if st.button("Generate Schedule", type="primary"):
                    with st.spinner("Generating schedule..."):
                        schedule = generate_schedule(selected_algorithm)
                        if schedule:
                            st.success("Schedule generated successfully!")
                            st.rerun()

def show_schedule_generator():
    """Show schedule generation interface"""
    st.header("Schedule Generator")

    # Add schedule generation options
    algorithm_options = [
        "Constraint Satisfaction (CSP)",
        "Genetic Algorithm"
    ]

    # Load config settings
    current_settings = load_config()
    room_types = current_settings["rooms"]["room_types"]
    default_num_rooms = len(room_types)

    # Display current data summary
    with st.expander("Current Data for Scheduling", expanded=True):
        with get_db_context() as db:
            num_teachers = db.query(TeacherModel).count()
            num_courses = db.query(CourseModel).count() 
            num_students = db.query(StudentModel).count()

            if num_teachers == 0 or num_courses == 0:
                st.warning("⚠️ Insufficient data for scheduling. Please add teachers and courses in the Data Management section.")
            else:
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Teachers", num_teachers)
                with col2:
                    st.metric("Courses", num_courses)
                with col3:
                    st.metric("Students", num_students)

                # Show sample of courses and teachers
                if num_courses > 0:
                    courses = db.query(CourseModel).limit(5).all()
                    course_names = [f"{c.course_id}: {c.name}" for c in courses]
                    if len(course_names) > 0:
                        st.write("Sample courses:")
                        st.write(", ".join(course_names))
                        if num_courses > 5:
                            st.caption(f"...and {num_courses-5} more")

    # Create tabs for different algorithm settings
    tabs = st.tabs(["Algorithm Selection", "Room Settings", "Time Settings", "Advanced Settings"])

    with tabs[0]:
        st.subheader("Select Scheduling Algorithm")
        selected_algorithm = st.selectbox(
            "Scheduling algorithm",
            algorithm_options,
            index=0 if st.session_state.scheduling_algorithm == "Constraint Satisfaction (CSP)" else 1
        )

        # Update session state with selected algorithm
        st.session_state.scheduling_algorithm = selected_algorithm

        # Brief description of the selected algorithm
        if selected_algorithm == "Constraint Satisfaction (CSP)":
            st.info("""
            The Constraint Satisfaction algorithm tries to find a valid timetable by systematically 
            assigning courses to rooms and time slots while respecting all constraints.
            This algorithm is faster but may not always find the optimal solution.
            """)
        else:
            st.info("""
            The Genetic Algorithm uses evolutionary techniques to find an optimal timetable.
            It starts with multiple random schedules and iteratively improves them through
            generations of selection, crossover, and mutation.
            This algorithm is slower but often produces better results for complex schedules.
            """)

    with tabs[1]:
        st.subheader("Room Configuration")

        # Show existing room types
        st.write("Current configured rooms:")
        st.code(", ".join(room_types))

        # Option to modify room count
        num_rooms = st.number_input(
            "Number of Rooms to Use",
            min_value=1,
            max_value=20,
            value=default_num_rooms,
            help="Specify how many rooms should be used in schedule generation"
        )

        st.caption("Note: Room types are defined in Institution Settings. Here you can specify how many to use for scheduling.")

    with tabs[2]:
        st.subheader("Time Settings")

        # Display current time settings from configuration
        start_hour = current_settings["academic_time"]["start_hour"]
        end_hour = current_settings["academic_time"]["end_hour"]
        class_duration = current_settings["academic_time"]["class_duration"]
        break_duration = current_settings["academic_time"]["break_duration"]

        st.write(f"Current academic hours: {start_hour}:00 - {end_hour}:00")
        st.write(f"Class duration: {class_duration} hours")
        st.write(f"Break between classes: {int(break_duration * 60)} minutes")

        st.caption("Note: Time settings can be modified in Institution Settings.")

    with tabs[3]:
        st.subheader("Advanced Settings")

        # Show algorithm-specific parameters
        if selected_algorithm == "Genetic Algorithm":
            st.write("Genetic Algorithm Settings")

            population_size = st.slider(
                "Population Size",
                min_value=10,
                max_value=200,
                value=50,
                step=10,
                help="Larger values may produce better schedules but take longer to compute"
            )

            mutation_rate = st.slider(
                "Mutation Rate",
                min_value=0.0,
                max_value=0.5,
                value=0.1,
                step=0.05,
                help="Higher values increase exploration but may reduce stability"
            )

            # Student conflict weight setting
            student_conflict_weight = st.slider(
                "Student Conflict Weight",
                min_value=1.0,
                max_value=10.0,
                value=3.0,
                step=0.5,
                help="Higher values prioritize minimizing student enrollment conflicts"
            )

            st.session_state.scheduling_settings["student_conflict_weight"] = student_conflict_weight
        else:
            st.write("CSP Algorithm Settings")
            st.write("The Constraint Satisfaction algorithm does not have adjustable parameters.")

        # Add quick link to data management
        st.write("---")
        if st.button("Go to Data Management"):
            st.session_state.last_page = "Generate Schedule"
            st.rerun()

    # Store settings in session state
    if "scheduling_settings" not in st.session_state:
        st.session_state.scheduling_settings = {}

    st.session_state.scheduling_settings["num_rooms"] = num_rooms

    if selected_algorithm == "Genetic Algorithm":
        st.session_state.scheduling_settings["population_size"] = population_size
        st.session_state.scheduling_settings["mutation_rate"] = mutation_rate

    # Generate button
    if st.button("Generate New Schedule", type="primary"):
        with st.spinner(f"Generating new schedule using {selected_algorithm}..."):
            schedule = generate_schedule(selected_algorithm)
            if schedule:
                st.success("Schedule generated successfully!")
                st.rerun()

def generate_sample_data():
    """Generate large sample data for the application based on institution settings"""
    with get_db_context() as db:
        try:
            # Check if data exists
            if db.query(TeacherModel).count() > 0:
                return False, "Data already exists. Please delete existing data first."

            # Get institution name from config
            from config import get_config_value
            institution_name = get_config_value("institution", "name", "Fast University Peshawar")

            # Setup for specific required numbers
            num_teachers = 25  # 25 teachers as requested
            num_rooms = 9      # 9 rooms as requested
            num_students = 300 # 300 students as requested
            num_courses = 50   # Create 50 courses (can be adjusted)

            # Departments based on FAST University structure
            departments = [
                'Computer Science', 'Electrical Engineering', 'Civil Engineering', 
                'Business Administration', 'Mathematics', 'Physics', 'Humanities',
                'Software Engineering', 'Data Science'
            ]

            # Local Pakistani names for more relevant sample data
            professor_first_names = [
                'Muhammad', 'Ahmed', 'Ali', 'Hassan', 'Farhan', 'Imran', 'Kamran',
                'Adnan', 'Fahad', 'Bilal', 'Zulfiqar', 'Tariq', 'Shahid', 'Naveed',
                'Saad', 'Asif', 'Sajid', 'Usman', 'Rashid', 'Zahid', 'Nasir', 'Waqar',
                'Khalid', 'Faisal', 'Sohail'
            ]

            professor_last_names = [
                'Khan', 'Ahmed', 'Ali', 'Hassan', 'Malik', 'Shah', 'Qureshi',
                'Siddiqui', 'Bhatti', 'Chaudhry', 'Butt', 'Rana', 'Sheikh',
                'Baig', 'Mirza', 'Aslam', 'Raza', 'Shaikh', 'Hashmi', 'Farooq',
                'Akbar', 'Anwar', 'Iqbal', 'Javed', 'Saleem'
            ]

            # Generate teachers
            teachers = []
            for i in range(num_teachers):
                first_name = professor_first_names[i % len(professor_first_names)]
                last_name = professor_last_names[i % len(professor_last_names)]
                teachers.append(
                    TeacherModel(
                        teacher_id=f"T{i+1:03d}",
                        name=f"Prof. {first_name} {last_name}"
                    )
                )
            db.add_all(teachers)
            db.commit()

            # Course names for Pakistani university
            course_names = [
                # Computer Science
                'Introduction to Programming', 'Data Structures', 'Algorithms', 'Database Systems',
                'Computer Networks', 'Operating Systems', 'Software Engineering', 'Artificial Intelligence',
                'Machine Learning', 'Web Development', 'Mobile Computing', 'Computer Graphics',
                # Mathematics
                'Calculus I', 'Calculus II', 'Linear Algebra', 'Differential Equations',
                'Statistics', 'Probability Theory', 'Numerical Analysis', 'Discrete Mathematics',
                # Engineering
                'Electrical Circuits', 'Digital Logic Design', 'Signals and Systems', 'Control Systems',
                'Electromagnetics', 'Power Systems', 'Microprocessors', 'Communication Systems',
                # Civil Engineering
                'Structural Analysis', 'Fluid Mechanics', 'Soil Mechanics', 'Construction Materials',
                # Business
                'Principles of Management', 'Marketing', 'Financial Accounting', 'Economics',
                'Business Ethics', 'Entrepreneurship', 'Human Resource Management', 'Operations Management',
                # General Education
                'Technical Writing', 'Islamic Studies', 'Pakistan Studies', 'Professional Ethics',
                'Communication Skills', 'Foreign Language', 'Research Methodology', 'Project Management',
                'Data Analysis', 'Critical Thinking'
            ]

            # Generate courses with course codes by department
            courses = []
            dept_codes = {
                'Computer Science': 'CS', 
                'Electrical Engineering': 'EE', 
                'Civil Engineering': 'CE',
                'Business Administration': 'BA', 
                'Mathematics': 'MATH', 
                'Physics': 'PHY',
                'Software Engineering': 'SE', 
                'Data Science': 'DS', 
                'Humanities': 'HUM'
            }

            course_index = 0
            for i in range(num_courses):
                dept = departments[i % len(departments)]
                dept_code = dept_codes.get(dept, 'GEN')
                course_num = (i % 8) * 100 + (i % 3) * 10 + 1  # Creates course numbers like 101, 201, etc.

                courses.append(
                    CourseModel(
                        course_id=f"{dept_code}{course_num}",
                        name=course_names[course_index % len(course_names)],
                        teacher_id=teachers[i % num_teachers].teacher_id
                    )
                )
                course_index += 1

            db.add_all(courses)
            db.commit()

            # Student names (Pakistani names)
            student_first_names = [
                'Ali', 'Ahmed', 'Muhammad', 'Hassan', 'Hussain', 'Faisal', 'Imran', 'Usman',
                'Asad', 'Bilal', 'Fahad', 'Farhan', 'Kamran', 'Naveed', 'Saad', 'Tariq',
                'Zainab', 'Fatima', 'Ayesha', 'Sana', 'Hira', 'Sara', 'Maryam', 'Amina',
                'Nadia', 'Sadia', 'Farah', 'Saima', 'Mehwish', 'Rabia', 'Samina', 'Asma'
            ]

            student_last_names = [
                'Khan', 'Ahmed', 'Ali', 'Shah', 'Malik', 'Qureshi', 'Siddiqui', 'Bhatti',
                'Chaudhry', 'Butt', 'Rana', 'Sheikh', 'Baig', 'Mirza', 'Aslam', 'Raza',
                'Shaikh', 'Hashmi', 'Farooq', 'Akbar', 'Anwar', 'Iqbal', 'Javed', 'Saleem'
            ]

            # Generate students
            students = []
            for i in range(num_students):
                first = student_first_names[i % len(student_first_names)]
                last = student_last_names[i % len(student_last_names)]
                student = StudentModel(
                    student_id=f"FA{i+1:04d}",  # FAST student ID format
                    name=f"{first} {last}"
                )

                # Enroll each student in 4-7 courses based on their academic semester
                semester = (i % 8) + 1  # 1-8 semesters
                start_idx = ((semester - 1) * 6) % num_courses
                num_enrollments = 5 + (i % 3)  # 5-7 courses per student
                end_idx = min(start_idx + num_enrollments, num_courses)

                # Distribute students across courses
                if end_idx <= start_idx:
                    # Wrap around to beginning of course list
                    course_subset = courses[:num_enrollments]
                else:
                    course_subset = courses[start_idx:end_idx]

                student.enrolled_courses.extend(course_subset)
                students.append(student)

            db.add_all(students)
            db.commit()

            # Create room types for the configuration
            room_types = [f"Room-{i+1}" for i in range(num_rooms)]

            # Save institution configuration
            from config import set_config_value, save_config, load_config

            # Get current config and update it
            config = load_config()
            config["institution"]["name"] = institution_name
            config["rooms"]["room_types"] = room_types

            # Save the entire config to ensure consistency
            save_config(config)

            return True, f"Sample data generated successfully for {institution_name}! Created {num_teachers} teachers, {num_courses} courses, {num_students} students, and configured {num_rooms} rooms."
        except Exception as e:
            return False, f"Error generating sample data: {str(e)}"

def delete_all_data():
    """Delete all data from the database"""
    with get_db_context() as db:
        try:
            # Check if there is data to delete
            if db.query(TeacherModel).count() == 0:
                return False, "No data exists to delete."

            # Delete all data from tables in proper order
            db.query(ScheduleModel).delete()
            # For many-to-many relationship, clear the association table using text()
            db.execute(text("DELETE FROM student_course_enrollment"))
            db.query(StudentModel).delete()
            db.query(CourseModel).delete()
            db.query(TeacherModel).delete()
            db.commit()

            return True, "All data successfully deleted from the database."
        except Exception as e:
            db.rollback()
            return False, f"Error deleting data: {str(e)}"

def generate_small_sample_data():
    """Generate small sample data for the application - useful for testing"""
    with get_db_context() as db:
        try:
            # Check if data exists
            if db.query(TeacherModel).count() > 0:
                return False, "Data already exists. Please delete existing data first."

            # Get institution name from config
            from config import get_config_value
            institution_name = get_config_value("institution", "name", "Fast University Peshawar")

            # Setup for small sample data numbers
            num_teachers = 5  # 5 teachers
            num_rooms = 3     # 3 rooms
            num_students = 20 # 20 students
            num_courses = 10  # 10 courses

            # Simple data with Pakistani context
            teachers = [
                TeacherModel(teacher_id="T001", name="Prof. Muhammad Khan"),
                TeacherModel(teacher_id="T002", name="Dr. Ayesha Ahmed"),
                TeacherModel(teacher_id="T003", name="Prof. Imran Shah"),
                TeacherModel(teacher_id="T004", name="Dr. Fatima Akhtar"),
                TeacherModel(teacher_id="T005", name="Prof. Ali Hassan")
            ]
            db.add_all(teachers)
            db.commit()

            # Simple course list
            courses = [
                CourseModel(course_id="CS101", name="Introduction to Programming", teacher_id="T001"),
                CourseModel(course_id="CS201", name="Data Structures", teacher_id="T001"),
                CourseModel(course_id="MATH101", name="Calculus I", teacher_id="T002"),
                CourseModel(course_id="PHY101", name="Physics I", teacher_id="T003"),
                CourseModel(course_id="ENG101", name="English Composition", teacher_id="T004"),
                CourseModel(course_id="CS301", name="Database Systems", teacher_id="T005"),
                CourseModel(course_id="MATH201", name="Linear Algebra", teacher_id="T002"),
                CourseModel(course_id="CS401", name="Artificial Intelligence", teacher_id="T005"),
                CourseModel(course_id="CS102", name="Object-Oriented Programming", teacher_id="T001"),
                CourseModel(course_id="PKS101", name="Pakistan Studies", teacher_id="T004")
            ]
            db.add_all(courses)
            db.commit()

            # Create several students
            students = []
            pakistani_names = [
                "Ahmad", "Bilal", "Farah", "Hassan", "Imran",
                "Jamila", "Khalid", "Laila", "Malik", "Nadia",
                "Omar", "Parveen", "Rashid", "Sana", "Tariq",
                "Uzma", "Waseem", "Yasmin", "Zainab", "Adeel"
            ]

            for i in range(num_students):
                student = StudentModel(
                    student_id=f"S{i+1:03d}",
                    name=f"{pakistani_names[i]} {['Khan', 'Ahmed', 'Ali', 'Shah', 'Malik'][i % 5]}"
                )

                # Enroll in 3-4 random courses
                course_ids = [c.course_id for c in courses]
                import random
                num_enrollments = random.randint(3, 4)
                enrolled_courses = random.sample(course_ids, num_enrollments)

                course_list = db.query(CourseModel).filter(
                    CourseModel.course_id.in_(enrolled_courses)
                ).all()
                student.enrolled_courses.extend(course_list)

                students.append(student)

            db.add_all(students)
            db.commit()

            # Set room configuration
            room_list = ["Room-1", "Room-2", "Room-3"]
            set_config_value("rooms", "room_types", room_list)

            return True, f"Small sample data generated successfully. Created {num_teachers} teachers, {num_courses} courses, and {num_students} students."

        except Exception as e:
            db.rollback()
            return False, f"Error generating sample data: {str(e)}"

from typing import List, Tuple

def generate_custom_room_sample_data(num_teachers: int, num_students: int, num_rooms: int, room_names: List[str], num_courses: int = 50) -> Tuple[bool, str]:
    """Generate sample data with custom room configuration and Pakistani names"""
    with get_db_context() as db:
        try:
            # Check if data exists
            if db.query(TeacherModel).count() > 0:
                return False, "Data already exists. Please delete existing data first."

            # Get institution name from config
            institution_name = get_config_value("institution", "name", "Fast University Peshawar")

            # Hardcoded Pakistani names
            teacher_first_names = [
                'Muhammad', 'Ahmed', 'Ali', 'Hassan', 'Farhan', 'Imran', 'Kamran',
                'Adnan', 'Fahad', 'Bilal', 'Zulfiqar', 'Tariq', 'Shahid', 'Naveed',
                'Saad', 'Asif', 'Sajid', 'Usman', 'Rashid', 'Zahid', 'Nasir', 'Waqar',
                'Khalid', 'Faisal', 'Sohail'
            ]

            teacher_last_names = [
                'Khan', 'Ahmed', 'Ali', 'Malik', 'Shah', 'Qureshi', 'Siddiqui',
                'Bhatti', 'Chaudhry', 'Butt', 'Rana', 'Sheikh', 'Baig', 'Mirza',
                'Aslam', 'Raza', 'Shaikh', 'Hashmi', 'Farooq', 'Akbar'
            ]

            # Generate teachers with Pakistani names
            teachers = []
            for i in range(num_teachers):
                first_name = teacher_first_names[i % len(teacher_first_names)]
                last_name = teacher_last_names[i % len(teacher_last_names)]
                teachers.append(
                    TeacherModel(
                        teacher_id=f"T{i+1:03d}",
                        name=f"Dr. {first_name} {last_name}"
                    )
                )
            db.add_all(teachers)
            db.commit()

            # Course list with actual course names
            course_names = [
                'Programming Fundamentals', 'Data Structures', 'Database Systems',
                'Computer Networks', 'Operating Systems', 'Software Engineering',
                'Artificial Intelligence', 'Web Development', 'Mobile Computing',
                'Digital Logic Design', 'Computer Architecture', 'Theory of Automata',
                'Information Security', 'Cloud Computing', 'Machine Learning',
                'Computer Graphics', 'Human Computer Interaction', 'Software Testing',
                'Parallel Computing', 'Computer Vision'
            ]

            # Generate courses
            courses = []
            for i in range(num_courses):
                courses.append(
                    CourseModel(
                        course_id=f"CS{(i+1)*100}",
                        name=course_names[i % len(course_names)],  # Cycle through course names if needed
                        teacher_id=teachers[i % num_teachers].teacher_id
                    )
                )
            db.add_all(courses)
            db.commit()

            # Generate students
            students = []
            for i in range(num_students):
                student = StudentModel(
                    student_id=f"FA{i+1:04d}",
                    name=f"{['Ali', 'Hassan', 'Fatima', 'Sara', 'Ahmed'][i%5]} {['Khan', 'Shah', 'Malik', 'Ahmed', 'Qureshi'][i%5]}"
                )
                # Enroll in 4-5 random courses
                num_enrollments = random.randint(4, 5)
                course_subset = random.sample(courses, num_enrollments)
                student.enrolled_courses.extend(course_subset)
                students.append(student)

            db.add_all(students)
            db.commit()

            # Save room configuration
            from config import set_config_value, save_config, load_config
            config = load_config()
            config["rooms"]["room_types"] = room_names[:num_rooms]
            save_config(config)

            return True, f"Custom sample data generated successfully with {num_rooms} rooms! Created {num_teachers} teachers, {len(courses)} courses, and {num_students} students."

        except Exception as e:
            db.rollback()
            return False, f"Error generating sample data: {str(e)}"

def show_utilities():
    """Show utilities section with sample data generation and data deletion"""
    st.header("Utilities")

    # Create tabs for sample data generation options and data deletion
    tabs = st.tabs(["Small Sample Data", "Large Sample Data", "Custom Room Data", "Data Deletion"])

    with tabs[0]:
        st.subheader("Generate Small Sample Data")
        st.write("""
        This utility will generate a small sample dataset for quick testing:
        - 5 Teachers
        - 10 Courses
        - 20 Students (with enrollments)
        - 3 Rooms

        This is perfect for testing the basic functionality of the scheduler.
        """)

        if st.button("Generate Small Sample Data", type="primary", key="small_sample"):
            with st.spinner("Generating small sample data..."):
                success, message = generate_small_sample_data()
                if success:
                    st.success(message)
                    # Refresh the page to update sidebar stats
                    st.rerun()
                else:
                    st.error(message)

    with tabs[1]:
        st.subheader("Generate Large Sample Data")
        st.write("""
        This utility will generate a comprehensive sample dataset:
        - 25 Teachers
        - 50 Courses
        - 300 Students (with enrollments)
        - 9 Rooms

        Ideal for testing complex scheduling scenarios and algorithm performance.
        """)

        if st.button("Generate Large Sample Data", type="primary", key="large_sample"):
            with st.spinner("Generating large sample data..."):
                success, message = generate_sample_data()
                if success:
                    st.success(message)
                    # Refresh the page to update sidebar stats
                    st.rerun()
                else:
                    st.error(message)

    with tabs[2]:
        st.subheader("Generate Custom Sample Data")
        st.write("""
        This utility will generate a sample dataset with your custom configuration.
        You can specify the number of teachers, students, and rooms.
        Names will be automatically generated using Pakistani names.
        """)

        # Configuration inputs
        num_teachers = st.number_input("Number of Teachers", min_value=1, max_value=50, value=5)
        num_students = st.number_input("Number of Students", min_value=1, max_value=500, value=20)
        num_rooms = st.number_input("Number of Rooms", min_value=1, max_value=20, value=3)

        # Dynamic room name inputs
        room_names = []
        cols = st.columns(2)
        for i in range(num_rooms):
            col_idx = i % 2
            with cols[col_idx]:
                room_name = st.text_input(f"Room {i+1} Name", value=f"Room-{i+1}", key=f"room_{i}")
                room_names.append(room_name)

        if st.button("Generate Custom Sample Data", type="primary", key="custom_sample"):
            with st.spinner("Generating custom sample data..."):
                success, message = generate_custom_room_sample_data(num_teachers, num_students, num_rooms, room_names)
                if success:
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)

    with tabs[3]:
        st.subheader("Delete All Data")
        st.write("""
        This utility will delete all data in the database:
        - All Teachers
        - All Courses
        - All Students (and enrollments)
        - All Schedule entries

        Warning: This action cannot be undone!
        """)

        confirm_col, delete_col = st.columns([1, 2])
        with confirm_col:
            confirm_delete_all = st.checkbox("I understand this action is irreversible", key="confirm_delete_all")

        with delete_col:
            if st.button("Delete All Data", type="primary", help="Warning: This cannot be undone!", key="delete_data", disabled=not confirm_delete_all):
                with st.spinner("Deleting all data..."):
                    success, message = delete_all_data()
                    if success:
                        st.success(message)
                        # Refresh the page to update sidebar stats
                        st.rerun()
                    else:
                        st.error(message)

def main():
    """Main application function"""
    st.set_page_config(
        page_title="Academic Timetable Scheduler",
        page_icon="📚",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    # Set custom styling
    set_custom_style()

    # Initialize session state
    init_session_state()

    # Sidebar navigation
    st.sidebar.image("https://cdn.jsdelivr.net/gh/twitter/twemoji@14.0.2/assets/svg/1f4cb.svg", width=50)
    st.sidebar.title("Timetable Scheduler")

    nav_options = [
        "Schedule Viewer",
        "Generate Schedule",
        "Data Management",
        "Institution Settings",
        "Utilities"
        ]

    selected_nav = st.sidebar.radio("Navigation", nav_options)

    # Add database stats in sidebar
    with get_db_context() as db:
        try:
            st.sidebar.markdown("---")
            st.sidebar.subheader("Database Stats")

            num_teachers = db.query(TeacherModel).count()
            num_courses = db.query(CourseModel).count()
            num_students = db.query(StudentModel).count()
            num_schedules = db.query(ScheduleModel).count()

            st.sidebar.markdown(f"👩‍🏫 **Teachers:** {num_teachers}")
            st.sidebar.markdown(f"📚 **Courses:** {num_courses}")
            st.sidebar.markdown(f"👨‍🎓 **Students:** {num_students}")
            st.sidebar.markdown(f"🗓️ **Schedule Entries:** {num_schedules}")
        except Exception as e:
            st.sidebar.warning(f"Database error: {str(e)}")

    # Main content area
    if selected_nav == "Schedule Viewer":
        show_schedule_view()
    elif selected_nav == "Generate Schedule":
        show_schedule_generator()
    elif selected_nav == "Data Management":
        show_data_management()
    elif selected_nav == "Institution Settings":
        show_institution_settings()
    elif selected_nav == "Utilities":
        show_utilities()

if __name__ == "__main__":
    main()