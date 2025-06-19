import pandas as pd
from typing import Dict, List, Tuple
import io
import random

def get_excel_template() -> io.BytesIO:
    """Generate a comprehensive Excel template with multiple sheets"""
    from config import get_config_value
    
    output = io.BytesIO()
    writer = pd.ExcelWriter(output, engine='xlsxwriter')
    workbook = writer.book

    # Add formats
    header_format = workbook.add_format({
        'bold': True,
        'bg_color': '#D9E1F2',
        'border': 1
    })

    # Get values from configuration
    rooms_count = len(get_config_value("rooms", "room_types", ["Lecture Hall", "Laboratory", "Seminar Room", "Conference Room"]))
    start_hour = get_config_value("academic_time", "start_hour", 8)
    end_hour = get_config_value("academic_time", "end_hour", 17)
    academic_year = get_config_value("institution", "academic_year", "2025-2026")
    departments = get_config_value("departments", None, [
        "Computer Science", 
        "Electrical Engineering", 
        "Mechanical Engineering", 
        "Business Administration", 
        "Mathematics"
    ])
    
    # Configuration sheet with institution-specific data
    config_df = pd.DataFrame({
        'Parameter': [
            'Institution Name', 
            'Academic Year',
            'Number of Rooms', 
            'Working Hours Start', 
            'Working Hours End',
            'Class Duration',
            'Break Duration',
            'Lunch Break Hours'
        ],
        'Value': [
            get_config_value("institution", "name", "University of Technology"),
            academic_year,
            rooms_count, 
            f'{start_hour:02d}:00', 
            f'{end_hour:02d}:00',
            f'{get_config_value("academic_time", "class_duration", 1.5)} hours',
            f'{get_config_value("academic_time", "break_duration", 0.25) * 60} minutes',
            f'{get_config_value("scheduling", "lunch_hour_start", 12)}:00-{get_config_value("scheduling", "lunch_hour_end", 13)}:00'
        ], 
        'Description': [
            'Name of the institution',
            'Current academic year',
            'Total number of available classrooms',
            'Start time of the academic day (24-hour format)',
            'End time of the academic day (24-hour format)',
            'Standard duration of a class period',
            'Break time between classes',
            'Lunch break hours (optional)'
        ]
    })
    config_df.to_excel(writer, sheet_name='Configuration', index=False)
    config_sheet = writer.sheets['Configuration']
    config_sheet.set_column('A:A', 20)
    config_sheet.set_column('B:B', 25)
    config_sheet.set_column('C:C', 40)

    # Teachers template with more details
    teacher_template = pd.DataFrame(columns=[
        'Teacher ID', 'Name', 'Department', 'Specialization',
        'Max Hours Per Day', 'Preferred Start Time', 'Preferred End Time'
    ])
    num_teachers = 20 # Increased number of teachers
    for i in range(num_teachers):
        teacher_template.loc[i] = [
            f'T{str(i+1).zfill(3)}', f'Teacher {i+1}', 'Department ' + str(random.randint(1,5)), 'Specialization ' + str(random.randint(1,3)),
            random.randint(4, 8), '09:00', '16:00'
        ]
    teacher_template.to_excel(writer, sheet_name='Teachers', index=False)
    teacher_sheet = writer.sheets['Teachers']
    for col, width in enumerate([12, 20, 15, 20, 15, 15, 15]):
        teacher_sheet.set_column(col, col, width)

    # Courses template with comprehensive details
    course_template = pd.DataFrame(columns=[
        'Course ID', 'Course Name', 'Department', 'Teacher ID',
        'Duration (Hours)', 'Required Room Type', 'Max Students',
        'Prerequisites', 'Course Level'
    ])
    num_courses = 50 #Increased number of courses
    for i in range(num_courses):
        course_template.loc[i] = [
            f'C{str(i+1).zfill(3)}', f'Course {i+1}', 'Department ' + str(random.randint(1,5)), f'T{str(random.randint(1,num_teachers)).zfill(3)}',
            random.uniform(1, 3), random.choice(['Lab', 'Lecture', 'Seminar']), random.randint(20, 40), 'None', random.choice(['Beginner', 'Intermediate', 'Advanced'])
        ]
    course_template.to_excel(writer, sheet_name='Courses', index=False)
    course_sheet = writer.sheets['Courses']
    for col, width in enumerate([10, 25, 15, 12, 15, 15, 12, 20, 15]):
        course_sheet.set_column(col, col, width)


    # Rooms template with detailed specifications
    rooms_template = pd.DataFrame(columns=[
        'Room ID', 'Room Type', 'Building', 'Floor', 'Capacity',
        'Has Projector', 'Has Computers', 'Special Equipment'
    ])
    for i in range(11): # 11 rooms
        rooms_template.loc[i] = [
            f'R{str(i+1).zfill(3)}', random.choice(['Lab', 'Lecture', 'Seminar']), 'Main Building', '1',
            random.randint(20, 40), random.choice([True, False]), random.choice([True, False]), 'None'
        ]
    rooms_template.to_excel(writer, sheet_name='Rooms', index=False)
    rooms_sheet = writer.sheets['Rooms']
    for col, width in enumerate([10, 15, 15, 8, 10, 12, 12, 25]):
        rooms_sheet.set_column(col, col, width)

    # Students template with comprehensive details
    student_template = pd.DataFrame(columns=[
        'Student ID', 'Name', 'Department', 'Year', 'Semester',
        'Enrolled Courses', 'Preferred Start Time', 'Preferred End Time',
        'Special Requirements'
    ])
    num_students = 100 # Increased number of students
    for i in range(num_students):
        student_template.loc[i] = [
            f'S{str(i+1).zfill(3)}', f'Student {i+1}', 'Department ' + str(random.randint(1,5)), random.randint(1, 4), random.randint(1, 2),
            ','.join([f'C{str(random.randint(1, num_courses)).zfill(3)}' for _ in range(random.randint(3,5))]), '09:00', '16:00', 'None'
        ]
    student_template.to_excel(writer, sheet_name='Students', index=False)
    student_sheet = writer.sheets['Students']
    for col, width in enumerate([10, 20, 15, 8, 8, 30, 15, 15, 20]):
        student_sheet.set_column(col, col, width)

    # Add detailed instructions sheet
    instructions = [
        ['Academic Timetable Scheduler - Data Entry Instructions'],
        [''],
        ['IMPORTANT: This file contains example data in all sheets. Replace with your actual data but keep the same format.'],
        [''],
        ['1. Configuration Sheet:'],
        ['   - Institution Name: e.g., "University of Technology"'],
        ['   - Academic Year: e.g., "2023-2024"'],
        ['   - Working Hours: e.g., Start "08:00", End "17:00"'],
        [''],
        ['2. Teachers Sheet Format:'],
        ['   - Teacher ID: Must be unique (e.g., T001, T002)'],
        ['   - Name: Full name (e.g., "John Smith")'],
        ['   - Department: e.g., "Computer Science", "Mathematics"'],
        ['   - Max Hours Per Day: Number between 4-8'],
        ['   - Preferred Times: Use 24-hour format (e.g., "09:00")'],
        [''],
        ['3. Courses Sheet Format:'],
        ['   - Course ID: Must be unique (e.g., C001, C002)'],
        ['   - Course Name: e.g., "Introduction to Programming"'],
        ['   - Teacher ID: Must match an existing Teacher ID'],
        ['   - Duration: Hours per session (e.g., 1.5, 2.0)'],
        ['   - Room Type: Must be either "Lab", "Lecture", or "Seminar"'],
        [''],
        ['4. Rooms Sheet Format:'],
        ['   - Room ID: Must be unique (e.g., R001, R002)'],
        ['   - Room Type: Must match course requirements'],
        ['   - Capacity: Maximum number of students'],
        ['   - Equipment: Use TRUE/FALSE for projector/computers'],
        [''],
        ['5. Students Sheet Format:'],
        ['   - Student ID: Must be unique (e.g., S001, S002)'],
        ['   - Enrolled Courses: Comma-separated Course IDs (e.g., "C001,C002,C003")'],
        ['   - Times: Use 24-hour format for preferences'],
        [''],
        ['Common Mistakes to Avoid:'],
        ['   1. Using invalid Teacher IDs in Courses sheet'],
        ['   2. Incorrect time formats (use 24-hour format)'],
        ['   3. Invalid room types (must match exactly: Lab, Lecture, Seminar)'],
        ['   4. Missing or duplicate IDs'],
        [''],
        ['Example: A valid row in Courses sheet:'],
        ['Course ID: C001, Name: Programming 101, Teacher ID: T001, Duration: 1.5, Room: Lecture, Max Students: 30'],
    ]

    instructions_sheet = workbook.add_worksheet('Instructions')
    for row_num, row_data in enumerate(instructions):
        instructions_sheet.write_row(row_num, 0, row_data)
    instructions_sheet.set_column('A:A', 60)

    writer.close()
    output.seek(0)
    return output

def process_excel_data(excel_file) -> Tuple[Dict, List[Dict], List[Dict], List[Dict], List[Dict]]:
    """Process comprehensive Excel file with all data"""
    try:
        # Read all sheets
        excel_data = pd.read_excel(excel_file, sheet_name=None)

        # Process configuration
        config = {}
        if 'Configuration' in excel_data:
            config_df = excel_data['Configuration']
            config = dict(zip(config_df['Parameter'], config_df['Value']))

        # Process teachers
        teachers = []
        if 'Teachers' in excel_data:
            for _, row in excel_data['Teachers'].iterrows():
                teachers.append({
                    'teacher_id': str(row['Teacher ID']),
                    'name': str(row['Name']),
                    'department': str(row['Department']),
                    'specialization': str(row['Specialization']),
                    'max_hours': float(row['Max Hours Per Day']),
                    'preferred_start': str(row['Preferred Start Time']),
                    'preferred_end': str(row['Preferred End Time'])
                })

        # Process courses
        courses = []
        if 'Courses' in excel_data:
            for _, row in excel_data['Courses'].iterrows():
                courses.append({
                    'course_id': str(row['Course ID']),
                    'name': str(row['Course Name']),
                    'department': str(row['Department']),
                    'teacher_id': str(row['Teacher ID']),
                    'duration': float(row['Duration (Hours)']),
                    'room_type': str(row['Required Room Type']),
                    'max_students': int(row['Max Students']),
                    'prerequisites': str(row['Prerequisites']),
                    'course_level': str(row['Course Level'])
                })

        # Process rooms
        rooms = []
        if 'Rooms' in excel_data:
            for _, row in excel_data['Rooms'].iterrows():
                rooms.append({
                    'room_id': str(row['Room ID']),
                    'room_type': str(row['Room Type']),
                    'building': str(row['Building']),
                    'floor': str(row['Floor']),
                    'capacity': int(row['Capacity']),
                    'has_projector': bool(row['Has Projector']),
                    'has_computers': bool(row['Has Computers']),
                    'special_equipment': str(row['Special Equipment'])
                })

        # Process students
        students = []
        if 'Students' in excel_data:
            for _, row in excel_data['Students'].iterrows():
                students.append({
                    'student_id': str(row['Student ID']),
                    'name': str(row['Name']),
                    'department': str(row['Department']),
                    'year': int(row['Year']),
                    'semester': int(row['Semester']),
                    'enrolled_courses': [c.strip() for c in str(row['Enrolled Courses']).split(',') if c.strip()],
                    'preferred_start': str(row['Preferred Start Time']),
                    'preferred_end': str(row['Preferred End Time']),
                    'special_requirements': str(row['Special Requirements'])
                })

        return config, teachers, courses, students, rooms

    except Exception as e:
        raise ValueError(f"Error processing Excel data: {str(e)}")

def validate_excel_data(teachers: List[Dict], courses: List[Dict], students: List[Dict], rooms: List[Dict]) -> List[str]:
    """Validate relationships between all entities"""
    errors = []

    # Check for duplicate IDs
    teacher_ids = [t['teacher_id'] for t in teachers]
    if len(teacher_ids) != len(set(teacher_ids)):
        errors.append("Duplicate Teacher IDs found")

    course_ids = [c['course_id'] for c in courses]
    if len(course_ids) != len(set(course_ids)):
        errors.append("Duplicate Course IDs found")

    room_ids = [r['room_id'] for r in rooms]
    if len(room_ids) != len(set(room_ids)):
        errors.append("Duplicate Room IDs found")

    student_ids = [s['student_id'] for s in students]
    if len(student_ids) != len(set(student_ids)):
        errors.append("Duplicate Student IDs found")

    # Check for valid teacher references in courses
    valid_teacher_ids = set(teacher_ids)
    for course in courses:
        if course['teacher_id'] not in valid_teacher_ids:
            errors.append(f"Course {course['course_id']} references non-existent Teacher ID: {course['teacher_id']}")

    # Check for valid course references in student enrollments
    valid_course_ids = set(course_ids)
    for student in students:
        invalid_courses = [c for c in student['enrolled_courses'] if c not in valid_course_ids]
        if invalid_courses:
            errors.append(f"Student {student['student_id']} is enrolled in non-existent courses: {', '.join(invalid_courses)}")

    return errors
