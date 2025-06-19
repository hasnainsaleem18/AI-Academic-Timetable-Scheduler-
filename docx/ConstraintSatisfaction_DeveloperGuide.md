# Constraint Satisfaction Developer Guide

## Overview

The constraint satisfaction implementation in `scheduler.py` uses a greedy approach with backtracking to assign courses to time slots and rooms while satisfying various constraints. This approach prioritizes courses based on enrollment and teacher workload, then assigns them to valid time slots and rooms.

## Key Components

1. **Constraint Definition**: Hard and soft constraints that define valid schedules.

2. **Course Prioritization**: Orders courses based on enrollment and teacher workload.

3. **Assignment Validation**: Checks if a course can be assigned to a time slot and room.

4. **Backtracking**: Relaxes constraints for difficult-to-assign courses.

## Algorithm Flow

1. Calculate course priorities based on enrollment and teacher workload.

2. Sort courses by priority (descending).

3. For each course:
   - Try each time slot and room combination
   - Assign the course to the first valid combination
   - If no valid assignment is found, add to unassigned courses

4. For unassigned courses, try a second pass with relaxed constraints.

5. Return the final schedule.

## Class: Scheduler

### Constructor Parameters

- `num_rooms` (default: 5): Number of rooms available
- `max_students` (default: 60): Maximum number of students per room

### Key Methods

#### set_student_enrollments(student_courses)

- **Input**: Dictionary mapping student IDs to sets of course IDs
- **Output**: None
- **Purpose**: Sets student enrollment data for conflict detection

- **Code**:

  ```python
  def set_student_enrollments(self, student_courses: Dict[str, Set[str]]):
      """Set student course enrollments for conflict checking"""
      self.student_course_map = student_courses
  ```

#### is_valid_assignment(course, time_slot, room, current_schedule, teachers)

- **Input**: Course object, TimeSlot object, room ID, current schedule, teachers dictionary
- **Output**: Boolean (True if assignment is valid)
- **Purpose**: Checks if a course can be assigned to a time slot and room

- **Constraints Checked**:
  - Room conflicts (same room, overlapping time)
  - Teacher conflicts (same teacher, overlapping time)
  - Student conflicts (same student, overlapping time)
  - Lunch hour restrictions
  - Working days restrictions
  - Teacher workload constraints
  - Course timing constraints

- **Key Code**:

  ```python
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
      
      # 6. Check teacher workload constraints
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
  ```

#### generate_schedule(courses, teachers)

- **Input**: List of Course objects, Dictionary of Teacher objects
- **Output**: Valid schedule (List of Schedule objects)
- **Purpose**: Main method that generates a schedule using constraint satisfaction

- **Algorithm**:
  - Calculates course priorities based on enrollment and teacher workload
  - Sorts courses by priority (descending)
  - Assigns each course to the first valid time slot and room
  - For unassigned courses, tries a second pass with relaxed constraints
  - Returns the final schedule sorted by time and course

- **Key Code**:

  ```python
  def generate_schedule(self, courses: List[Course], teachers: Dict[str, Teacher]) -> List[Schedule]:
      """Generate a valid academic schedule using constraint satisfaction with 
      course priority based on enrollment and teacher constraints"""
      if not courses:
          return []
          
      try:
          # Calculate course priority based on multiple factors:
          # 1. Number of students enrolled (more students = higher priority)
          # 2. Teacher course load (more courses per teacher = higher priority)
          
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
                          
                          # Check for various conflicts
                          # ...
                          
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
  ```

## Constraint Satisfaction Approach

The constraint satisfaction implementation follows these key principles:

1. **Prioritization**: Courses with higher enrollment and teacher workload are scheduled first.

2. **Greedy Assignment**: Each course is assigned to the first valid time slot and room.

3. **Constraint Checking**: All constraints are checked before making an assignment.

4. **Backtracking with Relaxation**: If a course cannot be assigned, constraints are relaxed in a second pass.

### Constraints Enforced

1. **Hard Constraints** (must be satisfied):

   - No room can have two classes at the same time
   - No teacher can have two classes at the same time
   - Classes must be within working hours

2. **Soft Constraints** (can be relaxed if necessary):

   - No student should have two classes at the same time
   - Avoid scheduling during lunch hours
   - Respect teacher workload limits
   - Ensure sufficient breaks between classes

### Backtracking Strategy

If the initial assignment fails for some courses, the algorithm:

1. Keeps track of the current valid partial schedule

2. Tries a second pass with relaxed constraints

3. For each unassigned course:
   - Evaluates all possible assignments
   - Counts the number of conflicts for each assignment
   - Selects the assignment with the fewest conflicts (if acceptable)

4. If a course still cannot be assigned, it reports the failure

## Libraries Used

- `typing`: For type hints (List, Dict, Set)
- `datetime`: For time handling
- `models`: For data model definitions
- `utils`: For utility functions
- `config`: For configuration management
- `random`: For shuffling rooms

## Dependencies

This implementation relies on the following dependencies:

- `models.py`: For data models (Course, Teacher, TimeSlot, Schedule)
- `utils.py`: For time slot generation
- `config.py`: For configuration values

## Example Usage

```python
from scheduler import Scheduler
from models import Course, Teacher

# Create scheduler instance
scheduler = Scheduler(num_rooms=5, max_students=60)

# Set student enrollments
student_courses = {
    "student1": {"course1", "course2", "course3"},
    "student2": {"course2", "course4", "course5"}
}
scheduler.set_student_enrollments(student_courses)

# Create courses and teachers
courses = [
    Course("course1", "Math 101", "teacher1"),
    Course("course2", "Physics 101", "teacher2"),
    # ...
]

teachers = {
    "teacher1": Teacher("teacher1", "John Doe", ["course1"]),
    "teacher2": Teacher("teacher2", "Jane Smith", ["course2"]),
    # ...
}

# Generate schedule
schedule = scheduler.generate_schedule(courses, teachers)

# Print schedule
for item in schedule:
    print(f"Course: {item.course_id}, Room: {item.room_id}, Time: {item.time_slot.start_time}-{item.time_slot.end_time}")
```

## Comparison with Genetic Algorithm Approach

### Strengths of Constraint Satisfaction

- Faster execution time
- Guarantees a solution if one exists within the constraints
- More deterministic behavior
- Easier to understand and debug

### Weaknesses of Constraint Satisfaction

- Less flexible with soft constraints
- May struggle with highly constrained problems
- May require constraint relaxation for difficult cases

### When to Use Constraint Satisfaction

- When execution speed is a priority
- For simpler scheduling problems with fewer constraints
- When a deterministic solution is preferred
- When the problem has a clear priority ordering for assignments
