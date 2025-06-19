from typing import List, Dict, Set
from datetime import time
from models import Course, Teacher, TimeSlot, Schedule
from utils import generate_time_slots
from config import get_config_value

class Scheduler:
    """Constraint-based scheduler for academic timetabling"""
    
    def __init__(self, num_rooms: int = 5, max_students: int = 60):
        self.time_slots = generate_time_slots()
        self.num_rooms = num_rooms
        self.max_students = max_students
        # Store student enrollment information for conflict checking
        self.student_course_map = {}  # Dict[student_id, Set[course_id]]
        
        # Get room types directly from configuration
        room_types = get_config_value("rooms", "room_types", [f"Room-{i+1}" for i in range(num_rooms)])
        
        # If room_types has fewer entries than num_rooms, add more rooms
        if len(room_types) < num_rooms:
            for i in range(len(room_types), num_rooms):
                room_types.append(f"Room-{i+1}")
        # If room_types has more entries than num_rooms, trim the list
        elif len(room_types) > num_rooms:
            room_types = room_types[:num_rooms]
            
        self.rooms = room_types
    
    def set_student_enrollments(self, student_courses: Dict[str, Set[str]]):
        """Set student course enrollments for conflict checking"""
        self.student_course_map = student_courses
    
    def is_valid_assignment(self, course: Course, time_slot: TimeSlot, room: str, 
                           current_schedule: List[Schedule], teachers: Dict[str, Teacher]) -> bool:
        """Check if a course can be assigned to a time slot and room"""
        teacher_id = course.teacher_id
        course_id = course.course_id
        
        # 1. Check for room scheduling conflicts - No two classes in the same room at the same time
        for existing in current_schedule:
            if existing.room_id == room and existing.time_slot.overlaps(time_slot):
                return False
                
            # 2. Check for teacher scheduling conflicts - No teacher can have two classes at the same time
            if existing.teacher_id == teacher_id and existing.time_slot.overlaps(time_slot):
                return False
            
            # 3. Check for student conflicts - No student can have two classes at the same time
            if self.student_course_map:
                for student_id, courses in self.student_course_map.items():
                    if course_id in courses and existing.course_id in courses and time_slot.overlaps(existing.time_slot):
                        return False
        
        # 4. Check lunch hour restrictions
        avoid_lunch = get_config_value("scheduling", "avoid_lunch_hour", False)
        if avoid_lunch:
            lunch_start = get_config_value("scheduling", "lunch_hour_start", 12)
            lunch_end = get_config_value("scheduling", "lunch_hour_end", 13)
            
            lunch_start_time = time(lunch_start, 0)
            lunch_end_time = time(lunch_end, 0)
            
            # Check if time slot overlaps with lunch hour
            if (time_slot.start_time <= lunch_end_time and time_slot.end_time >= lunch_start_time):
                return False
        
        # 5. Check working days
        # Assuming time_slot has a day attribute or can be associated with a specific day
        # For now, this is a placeholder for future enhancements
        working_days = get_config_value("academic_time", "working_days", 
                                       ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"])
        allow_weekend = get_config_value("scheduling", "allow_weekend_classes", False)
        
        # Future enhancement: Check if time_slot's day is in working_days
        
        # 6. Check teacher workload constraints
        # Count how many classes the teacher already has on this day/time
        teacher_classes_count = sum(1 for s in current_schedule if s.teacher_id == teacher_id)
        consecutive_limit = get_config_value("scheduling", "consecutive_classes_limit", 3)
        
        # If teacher has reached the consecutive limit, don't assign more
        if teacher_classes_count >= consecutive_limit:
            # Check if there's a break before assigning more
            has_break = True  # Assume true initially, then check all existing schedules
            for existing in current_schedule:
                if existing.teacher_id == teacher_id:
                    # If the time difference between end of existing class and start of new is less than break duration
                    break_duration = get_config_value("academic_time", "break_duration", 0.25) * 60  # in minutes
                    
                    # This is a simplified check - in a real system, you'd need to check actual times
                    if abs((existing.time_slot.end_time.hour * 60 + existing.time_slot.end_time.minute) - 
                           (time_slot.start_time.hour * 60 + time_slot.start_time.minute)) < break_duration:
                        has_break = False
                        break
            
            # Only allow if there's a sufficient break
            if not has_break:
                return False
                
        # 7. Check for course timing constraints (e.g., courses must be within working hours)
        day_start = get_config_value("academic_time", "start_hour", 8)
        day_end = get_config_value("academic_time", "end_hour", 17)
        
        if (time_slot.start_time.hour < day_start or 
            time_slot.end_time.hour > day_end or
            (time_slot.end_time.hour == day_end and time_slot.end_time.minute > 0)):
            return False
        
        # All constraints passed
        return True
    
    def generate_schedule(self, courses: List[Course], teachers: Dict[str, Teacher]) -> List[Schedule]:
        """Generate a valid academic schedule using constraint satisfaction with 
        course priority based on enrollment and teacher constraints"""
        if not courses:
            return []
            
        try:
            # Calculate course priority based on multiple factors:
            # 1. Number of students enrolled (more students = higher priority)
            # 2. Teacher course load (more courses per teacher = higher priority)
            # 3. Course interdependencies
            
            # Calculate student enrollment for each course
            course_enrollment = {}
            for course in courses:
                course_enrollment[course.course_id] = 0
                
            # Count enrollments from student_course_map
            if self.student_course_map:
                for student_id, enrolled_courses in self.student_course_map.items():
                    for course_id in enrolled_courses:
                        if course_id in course_enrollment:
                            course_enrollment[course_id] += 1
            
            # Create a combined priority metric
            course_priority = {}
            for course in courses:
                teacher_courses_count = len(teachers[course.teacher_id].courses) if course.teacher_id in teachers else 0
                enrollment_count = course_enrollment.get(course.course_id, 0)
                
                # Weighted priority formula
                priority = (enrollment_count * 3) + (teacher_courses_count * 2)
                course_priority[course.course_id] = priority
            
            # Sort courses by combined priority (descending)
            sorted_courses = sorted(courses, 
                                  key=lambda c: course_priority.get(c.course_id, 0),
                                  reverse=True)
            
            # Initialize schedule
            schedule = []
            unassigned_courses = []
            
            # For each course, find valid time slot and room
            for course in sorted_courses:
                assigned = False
                
                # Get course-specific constraints
                working_days = get_config_value("academic_time", "working_days", 
                                             ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"])
                allow_weekend = get_config_value("scheduling", "allow_weekend_classes", False)
                
                # Sort time slots by preferability (e.g., earlier in the day might be preferred)
                sorted_time_slots = sorted(self.time_slots, 
                                          key=lambda ts: (ts.start_time.hour, ts.start_time.minute))
                
                # Try each possible time slot and room
                for time_slot in sorted_time_slots:
                    if assigned:
                        break
                        
                    # Get rooms sorted by appropriate criteria (e.g., capacity)
                    # If we had room capacity data, we would sort by closest match to class size
                    room_capacity = get_config_value("rooms", "default_room_capacity", 30)
                    
                    # For now, shuffle rooms to avoid bias
                    import random
                    shuffled_rooms = list(self.rooms)
                    random.shuffle(shuffled_rooms)
                    
                    for room in shuffled_rooms:
                        # Check if the assignment is valid
                        if self.is_valid_assignment(course, time_slot, room, schedule, teachers):
                            # Valid assignment found
                            schedule.append(Schedule(
                                course_id=course.course_id,
                                room_id=room,
                                time_slot=time_slot,
                                teacher_id=course.teacher_id
                            ))
                            assigned = True
                            break
                
                if not assigned:
                    # If no valid assignment found for a course, add to unassigned list
                    unassigned_courses.append(course)
                    print(f"Warning: Could not initially assign {course.course_id} to any time slot and room")
            
            # Try a second pass with relaxed constraints for unassigned courses
            if unassigned_courses:
                print(f"Attempting second pass with {len(unassigned_courses)} unassigned courses...")
                
                # Create a backup of the current schedule to allow backtracking
                original_schedule = schedule.copy()
                
                # For each unassigned course, try more aggressive scheduling
                for course in unassigned_courses:
                    assigned = False
                    best_conflicts = float('inf')
                    best_assignment = None
                    
                    # Try each possible time slot and room, keeping track of number of conflicts
                    for time_slot in self.time_slots:
                        for room in self.rooms:
                            # Count conflicts rather than binary valid/invalid
                            conflicts = 0
                            
                            # Check for room conflicts
                            for existing in schedule:
                                if existing.room_id == room and existing.time_slot.overlaps(time_slot):
                                    conflicts += 1
                                
                                # Check for teacher conflicts (hard constraint)
                                if existing.teacher_id == course.teacher_id and existing.time_slot.overlaps(time_slot):
                                    conflicts += 10  # Higher weight for teacher conflicts
                                
                                # Check for student conflicts
                                if self.student_course_map:
                                    for student_id, student_courses in self.student_course_map.items():
                                        if course.course_id in student_courses and existing.course_id in student_courses:
                                            if time_slot.overlaps(existing.time_slot):
                                                conflicts += 1
                            
                            # Check lunch hour and working hours (soft constraints in second pass)
                            avoid_lunch = get_config_value("scheduling", "avoid_lunch_hour", False)
                            if avoid_lunch:
                                lunch_start = get_config_value("scheduling", "lunch_hour_start", 12)
                                lunch_end = get_config_value("scheduling", "lunch_hour_end", 13)
                                
                                lunch_start_time = time(lunch_start, 0)
                                lunch_end_time = time(lunch_end, 0)
                                
                                if (time_slot.start_time <= lunch_end_time and time_slot.end_time >= lunch_start_time):
                                    conflicts += 0.5  # Lower weight for lunch hour in second pass
                            
                            # If this assignment has fewer conflicts than best so far, update
                            if conflicts < best_conflicts:
                                best_conflicts = conflicts
                                best_assignment = (time_slot, room)
                    
                    # If we found an assignment with acceptable conflicts, use it
                    if best_assignment and best_conflicts <= 1:  # Allow at most 1 minor conflict
                        time_slot, room = best_assignment
                        schedule.append(Schedule(
                            course_id=course.course_id,
                            room_id=room,
                            time_slot=time_slot,
                            teacher_id=course.teacher_id
                        ))
                        assigned = True
                        print(f"Assigned {course.course_id} with {best_conflicts} conflicts in second pass")
                    
                    # If still not assigned, revert to original schedule
                    if not assigned:
                        print(f"Could not assign {course.course_id} even with relaxed constraints")
            
            # Sort schedule by time and course for readability
            return sorted(schedule, key=lambda x: (x.time_slot.start_time, x.course_id))
            
        except Exception as e:
            print(f"Error in schedule generation: {str(e)}")
            return []
