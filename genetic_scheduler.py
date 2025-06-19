import random
from typing import List, Dict, Set, Tuple
from datetime import time, datetime
from models import Course, Teacher, TimeSlot, Schedule
from utils import generate_time_slots
from config import get_config_value

class GeneticScheduler:
    def __init__(self, population_size=100, mutation_rate=0.2, num_rooms=None, student_conflict_weight=3.0):
        self.time_slots = generate_time_slots()
        
        # Get rooms directly from configuration or use the num_rooms parameter
        room_types = get_config_value("rooms", "room_types", ["Room-1", "Room-2", "Room-3", "Room-4", "Room-5"])
        
        # If num_rooms is specified, adjust the room list
        if num_rooms is not None:
            # If room_types has fewer entries than num_rooms, add more rooms
            if len(room_types) < num_rooms:
                for i in range(len(room_types), num_rooms):
                    room_types.append(f"Room-{i+1}")
            # If room_types has more entries than num_rooms, trim the list
            elif len(room_types) > num_rooms:
                room_types = room_types[:num_rooms]
        
        self.rooms = room_types
        
        # Get genetic algorithm parameters from configuration
        ga_pop_size = get_config_value("genetic_algorithm", "population_size", 50)
        ga_mutation_rate = get_config_value("genetic_algorithm", "mutation_rate", 0.1)
        ga_student_weight = get_config_value("genetic_algorithm", "student_conflict_weight", 3.0)
        
        # Use provided parameters first, fall back to configuration, then defaults
        self.population_size = population_size or ga_pop_size
        self.mutation_rate = mutation_rate or ga_mutation_rate
        self.student_conflict_weight = student_conflict_weight or ga_student_weight
        self.student_course_map = {}  # student_id -> Set[course_id]

    def set_student_enrollments(self, student_courses: Dict[str, Set[str]]):
        """Set student course enrollments for fitness calculation
        
        Args:
            student_courses: A dictionary mapping student IDs to sets of course IDs
        """
        self.student_course_map = student_courses

    def generate_random_schedule(self, courses: List[Course]) -> List[Schedule]:
        """Generate a random schedule with basic conflict avoidance"""
        schedule = []
        # Track assigned time slots and rooms for conflict avoidance
        room_time_slots = {}  # room_id -> list of assigned time slots
        teacher_time_slots = {}  # teacher_id -> list of assigned time slots
        
        # First shuffle courses to avoid bias
        shuffled_courses = courses.copy()
        random.shuffle(shuffled_courses)
        
        for course in shuffled_courses:
            # Try multiple random assignments to find a conflict-free slot
            max_attempts = 20  # Limit attempts to prevent infinite loops
            found_valid_slot = False
            
            for _ in range(max_attempts):
                time_slot = random.choice(self.time_slots)
                room_id = random.choice(self.rooms)
                
                # Check for room conflicts
                room_conflict = False
                if room_id in room_time_slots:
                    for used_slot in room_time_slots[room_id]:
                        if time_slot.overlaps(used_slot):
                            room_conflict = True
                            break
                
                # Check for teacher conflicts
                teacher_conflict = False
                if course.teacher_id in teacher_time_slots:
                    for used_slot in teacher_time_slots[course.teacher_id]:
                        if time_slot.overlaps(used_slot):
                            teacher_conflict = True
                            break
                
                # If no conflicts, use this slot
                if not room_conflict and not teacher_conflict:
                    # Update tracking dictionaries
                    if room_id not in room_time_slots:
                        room_time_slots[room_id] = []
                    room_time_slots[room_id].append(time_slot)
                    
                    if course.teacher_id not in teacher_time_slots:
                        teacher_time_slots[course.teacher_id] = []
                    teacher_time_slots[course.teacher_id].append(time_slot)
                    
                    # Add to schedule
                    schedule.append(Schedule(
                        course_id=course.course_id,
                        room_id=room_id,
                        time_slot=time_slot,
                        teacher_id=course.teacher_id
                    ))
                    found_valid_slot = True
                    break
            
            # If we couldn't find a valid slot after max attempts, assign anyway
            # (the genetic algorithm will work to resolve conflicts)
            if not found_valid_slot:
                time_slot = random.choice(self.time_slots)
                room_id = random.choice(self.rooms)
                schedule.append(Schedule(
                    course_id=course.course_id,
                    room_id=room_id,
                    time_slot=time_slot,
                    teacher_id=course.teacher_id
                ))
                
                # Still track this assignment even though it has conflicts
                if room_id not in room_time_slots:
                    room_time_slots[room_id] = []
                room_time_slots[room_id].append(time_slot)
                
                if course.teacher_id not in teacher_time_slots:
                    teacher_time_slots[course.teacher_id] = []
                teacher_time_slots[course.teacher_id].append(time_slot)
        
        return schedule

    def count_conflicts(self, schedule: List[Schedule]) -> float:
        """Count number of conflicts in a schedule, weighted by conflict type"""
        conflicts = 0.0
        
        # Get institution configuration
        consecutive_limit = get_config_value("scheduling", "consecutive_classes_limit", 3)
        day_start = get_config_value("academic_time", "start_hour", 8)
        day_end = get_config_value("academic_time", "end_hour", 17)
        break_duration = get_config_value("academic_time", "break_duration", 0.25) * 60  # in minutes
        working_days = get_config_value("academic_time", "working_days", ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"])
        allow_weekend = get_config_value("scheduling", "allow_weekend_classes", False)
        
        # Track teacher workload
        teacher_class_count = {}  # teacher_id -> count of classes
        teacher_consecutive_classes = {}  # teacher_id -> list of time slots
        
        # Check pairwise conflicts
        for i, slot1 in enumerate(schedule):
            # 1. Course timing conflict - outside working hours (hard constraint)
            if (slot1.time_slot.start_time.hour < day_start or 
                slot1.time_slot.end_time.hour > day_end or
                (slot1.time_slot.end_time.hour == day_end and slot1.time_slot.end_time.minute > 0)):
                conflicts += 10  # High penalty for timing conflicts
            
            # 2. Track teacher workload for later evaluation
            if slot1.teacher_id not in teacher_class_count:
                teacher_class_count[slot1.teacher_id] = 0
                teacher_consecutive_classes[slot1.teacher_id] = []
            
            teacher_class_count[slot1.teacher_id] += 1
            teacher_consecutive_classes[slot1.teacher_id].append(slot1.time_slot)
            
            # Process pairwise conflicts
            for slot2 in schedule[i+1:]:
                # 3. Room conflict: Same room, overlapping time (hard constraint)
                if (slot1.room_id == slot2.room_id and 
                    slot1.time_slot.overlaps(slot2.time_slot)):
                    conflicts += 10  # High penalty for room conflicts
                
                # 4. Teacher conflict: Same teacher, overlapping time (hard constraint)
                if (slot1.teacher_id == slot2.teacher_id and 
                    slot1.time_slot.overlaps(slot2.time_slot)):
                    conflicts += 10  # High penalty for teacher conflicts
                
                # 5. Equipment/Lab conflicts
                # Future enhancement: If we track equipment needs, check conflicts here
                
                # 6. Student conflicts (soft constraint - configurable priority)
                for student_id, courses in self.student_course_map.items():
                    if (slot1.course_id in courses and slot2.course_id in courses and
                        slot1.time_slot.overlaps(slot2.time_slot)):
                        conflicts += self.student_conflict_weight  # Weighted by importance
            
            # 7. Check lunch hour restrictions (medium priority)
            avoid_lunch = get_config_value("scheduling", "avoid_lunch_hour", False)
            if avoid_lunch:
                lunch_start = get_config_value("scheduling", "lunch_hour_start", 12)
                lunch_end = get_config_value("scheduling", "lunch_hour_end", 13)
                
                lunch_start_time = time(lunch_start, 0)
                lunch_end_time = time(lunch_end, 0)
                
                # Check if time slot overlaps with lunch hour
                if (slot1.time_slot.start_time <= lunch_end_time and 
                    slot1.time_slot.end_time >= lunch_start_time):
                    conflicts += 2  # Medium weight for lunch hour conflicts
        
        # 8. Teacher workload conflict - too many classes (medium priority)
        for teacher_id, count in teacher_class_count.items():
            if count > consecutive_limit + 1:  # Allow some flexibility with genetic algorithm
                conflicts += 2 * (count - consecutive_limit)  # Penalty grows with excess
            
            # 9. Check for insufficient breaks between classes (soft constraint)
            time_slots = teacher_consecutive_classes[teacher_id]
            if len(time_slots) > 1:
                # Sort by start time
                time_slots.sort(key=lambda ts: (ts.start_time.hour, ts.start_time.minute))
                
                for k in range(len(time_slots) - 1):
                    # Calculate time gap in minutes
                    end_time_mins = time_slots[k].end_time.hour * 60 + time_slots[k].end_time.minute
                    next_start_mins = time_slots[k+1].start_time.hour * 60 + time_slots[k+1].start_time.minute
                    
                    gap = next_start_mins - end_time_mins
                    
                    # Check if gap is insufficient for a break
                    if 0 < gap < break_duration:
                        conflicts += 1  # Small penalty for insufficient breaks
        
        # 10. Exam scheduling conflicts
        # Future enhancement: If we track exams separately from regular classes
                
        return conflicts

    def fitness(self, schedule: List[Schedule]) -> float:
        """Calculate fitness score (lower is better)"""
        conflicts = self.count_conflicts(schedule)
        # Exponential decay for conflicts to more heavily penalize them
        return 1 / (1 + conflicts * conflicts * 0.1)  # Avoid division by zero

    def crossover(self, parent1: List[Schedule], parent2: List[Schedule]) -> List[Schedule]:
        """Create a new schedule by intelligently combining two parent schedules"""
        if not parent1 or not parent2:
            return parent1 or parent2
            
        # Identify courses in both parents
        parent1_courses = {schedule.course_id: schedule for schedule in parent1}
        parent2_courses = {schedule.course_id: schedule for schedule in parent2}
        
        # Ensure we have the same courses in both schedules
        if set(parent1_courses.keys()) != set(parent2_courses.keys()):
            # If course sets don't match, fall back to simple crossover
            crossover_point = random.randint(1, len(parent1) - 1)
            child = parent1[:crossover_point] + parent2[crossover_point:]
            return child
            
        # Approach 1: Uniform crossover (30% chance)
        if random.random() < 0.3:
            child = []
            for course_id in parent1_courses:
                # Choose from either parent with equal probability
                if random.random() < 0.5:
                    child.append(parent1_courses[course_id])
                else:
                    child.append(parent2_courses[course_id])
            return child
            
        # Approach 2: Conflict-aware crossover (50% chance)
        elif random.random() < 0.5:
            # Calculate conflicts for each course in both parents
            parent1_conflicts = {}
            parent2_conflicts = {}
            
            # Calculate conflicts for parent1
            for course_id, schedule in parent1_courses.items():
                conflicts = 0
                for other_id, other_schedule in parent1_courses.items():
                    if course_id != other_id:
                        # Room conflict
                        if schedule.room_id == other_schedule.room_id and schedule.time_slot.overlaps(other_schedule.time_slot):
                            conflicts += 10
                        # Teacher conflict
                        if schedule.teacher_id == other_schedule.teacher_id and schedule.time_slot.overlaps(other_schedule.time_slot):
                            conflicts += 10
                        # Student conflict
                        for student_id, courses in self.student_course_map.items():
                            if course_id in courses and other_id in courses and schedule.time_slot.overlaps(other_schedule.time_slot):
                                conflicts += self.student_conflict_weight
                parent1_conflicts[course_id] = conflicts
                
            # Calculate conflicts for parent2
            for course_id, schedule in parent2_courses.items():
                conflicts = 0
                for other_id, other_schedule in parent2_courses.items():
                    if course_id != other_id:
                        # Room conflict
                        if schedule.room_id == other_schedule.room_id and schedule.time_slot.overlaps(other_schedule.time_slot):
                            conflicts += 10
                        # Teacher conflict
                        if schedule.teacher_id == other_schedule.teacher_id and schedule.time_slot.overlaps(other_schedule.time_slot):
                            conflicts += 10
                        # Student conflict
                        for student_id, courses in self.student_course_map.items():
                            if course_id in courses and other_id in courses and schedule.time_slot.overlaps(other_schedule.time_slot):
                                conflicts += self.student_conflict_weight
                parent2_conflicts[course_id] = conflicts
            
            # Take the schedule with fewer conflicts for each course
            child = []
            for course_id in parent1_courses:
                if parent1_conflicts[course_id] <= parent2_conflicts[course_id]:
                    child.append(parent1_courses[course_id])
                else:
                    child.append(parent2_courses[course_id])
            return child
            
        # Approach 3: Traditional single-point crossover (20% chance) - fall back method
        else:
            crossover_point = random.randint(1, len(parent1) - 1)
            child = parent1[:crossover_point] + parent2[crossover_point:]
            return child

    def mutate(self, schedule: List[Schedule]) -> List[Schedule]:
        """Intelligently modify a schedule to reduce conflicts"""
        if not schedule:
            return schedule
            
        # Calculate current fitness to adjust mutation rate
        current_fitness = self.fitness(schedule)
        # Increase mutation rate for poor solutions
        adaptive_mutation_rate = self.mutation_rate * (1 + (1 - current_fitness) * 2)
            
        # Calculate conflicts for each schedule item to identify problematic ones
        item_conflicts = []
        
        for i, slot1 in enumerate(schedule):
            conflicts = 0
            # Check room conflicts
            for j, slot2 in enumerate(schedule):
                if i != j and slot1.room_id == slot2.room_id and slot1.time_slot.overlaps(slot2.time_slot):
                    conflicts += 10
                    
            # Check teacher conflicts
            for j, slot2 in enumerate(schedule):
                if i != j and slot1.teacher_id == slot2.teacher_id and slot1.time_slot.overlaps(slot2.time_slot):
                    conflicts += 10
                                # Check student conflicts
                for student_id, enrolled_courses in self.student_course_map.items():
                    for j, slot2 in enumerate(schedule):
                        if i != j and slot1.course_id in enrolled_courses and slot2.course_id in enrolled_courses and slot1.time_slot.overlaps(slot2.time_slot):
                            conflicts += self.student_conflict_weight
                        
            item_conflicts.append((conflicts, i))
        
        # Sort by conflict count (highest first)
        item_conflicts.sort(reverse=True)
        
        # Apply mutations with higher probability to problematic slots
        for conflict_score, idx in item_conflicts:
            # Higher conflict scores have higher mutation probability
            mutation_probability = min(1.0, adaptive_mutation_rate * (1 + conflict_score/3))
            
            if random.random() < mutation_probability:
                # For high conflict items, try to find a better assignment
                if conflict_score > 5:  # Only do intelligent fix for significant conflicts
                    current_slot = schedule[idx]
                    
                    # Track existing assignments for conflict checking
                    room_time_slots = {}  # room_id -> list of time slots
                    teacher_time_slots = {}  # teacher_id -> list of time slots
                    
                    # Build the conflict tracking lists (excluding the current slot)
                    for i, slot in enumerate(schedule):
                        if i != idx:
                            # Track room usage
                            if slot.room_id not in room_time_slots:
                                room_time_slots[slot.room_id] = []
                            room_time_slots[slot.room_id].append(slot.time_slot)
                            
                            # Track teacher assignments
                            if slot.teacher_id not in teacher_time_slots:
                                teacher_time_slots[slot.teacher_id] = []
                            teacher_time_slots[slot.teacher_id].append(slot.time_slot)
                    
                    # Try several times to find a better assignment
                    max_fix_attempts = 10
                    found_conflict_free = False
                    
                    for _ in range(max_fix_attempts):
                        # Try a new time slot and room
                        new_time_slot = random.choice(self.time_slots)
                        new_room_id = random.choice(self.rooms)
                        
                        # Check room conflicts with new assignment
                        room_conflict = False
                        if new_room_id in room_time_slots:
                            for used_slot in room_time_slots[new_room_id]:
                                if new_time_slot.overlaps(used_slot):
                                    room_conflict = True
                                    break
                        
                        # Check teacher conflicts with new assignment
                        teacher_conflict = False
                        if current_slot.teacher_id in teacher_time_slots:
                            for used_slot in teacher_time_slots[current_slot.teacher_id]:
                                if new_time_slot.overlaps(used_slot):
                                    teacher_conflict = True
                                    break
                        
                        # If no conflicts, use this better assignment
                        if not room_conflict and not teacher_conflict:
                            schedule[idx].time_slot = new_time_slot
                            schedule[idx].room_id = new_room_id
                            found_conflict_free = True
                            break
                    
                    # If we couldn't find a conflict-free slot, make a random change anyway
                    if not found_conflict_free:
                        if random.random() < 0.5:
                            schedule[idx].time_slot = random.choice(self.time_slots)
                        else:
                            schedule[idx].room_id = random.choice(self.rooms)
                else:
                    # For low conflict items, just apply normal mutation
                    if random.random() < 0.5:
                        schedule[idx].time_slot = random.choice(self.time_slots)
                    else:
                        schedule[idx].room_id = random.choice(self.rooms)
                        
        return schedule

    def generate_schedule(self, courses: List[Course], teachers: Dict[str, Teacher]) -> List[Schedule]:
        """Generate a schedule using genetic algorithm with enhanced optimization"""
        if not courses:
            print("Error: No courses provided")
            return []
        
        # Validate course objects
        for course in courses:
            if not isinstance(course, Course):
                print(f"Error: Invalid course object found: {type(course)}")
                return []
            if not hasattr(course, 'course_id') or not course.course_id:
                print(f"Error: Course missing course_id: {course}")
                return []
            if not hasattr(course, 'teacher_id') or not course.teacher_id:
                print(f"Error: Course missing teacher_id: {course}")
                return []

        try:
            # Initialize a more diverse population with multiple initialization strategies
            population = []
            
            # Load additional institution settings for better schedule initialization
            avoid_lunch = get_config_value("scheduling", "avoid_lunch_hour", False)
            consecutive_limit = get_config_value("scheduling", "consecutive_classes_limit", 3)
            lunch_start = get_config_value("scheduling", "lunch_hour_start", 12)
            lunch_end = get_config_value("scheduling", "lunch_hour_end", 13)
            lunch_start_time = time(lunch_start, 0)
            lunch_end_time = time(lunch_end, 0)
            max_room_capacity = get_config_value("rooms", "max_room_capacity", 60)
            
            # 1. Completely random schedules but with conflict avoidance (40% of population)
            random_count = int(self.population_size * 0.4)
            for _ in range(random_count):
                population.append(self.generate_random_schedule(courses))
                
            # 2. Time-dispersed schedules (30% of population)
            # This strategy tries to spread courses evenly throughout available time slots
            # while respecting institution constraints
            dispersed_count = int(self.population_size * 0.3)
            for _ in range(dispersed_count):
                schedule = []
                # Assign time slots sequentially, cycling through rooms
                shuffled_courses = courses.copy()
                random.shuffle(shuffled_courses)
                
                # Create tracking dictionaries for conflict avoidance
                teacher_time_slots = {}  # teacher_id -> list of assigned time slots
                room_time_slots = {}  # room_id -> list of assigned time slots
                
                for course in shuffled_courses:
                    # Try to find a suitable time slot and room
                    found_valid_slot = False
                    
                    # Try each time slot in order
                    for time_slot_index in range(len(self.time_slots)):
                        # Skip lunch hour time slots if configured to avoid lunch hours
                        time_slot = self.time_slots[time_slot_index]
                        if avoid_lunch and (time_slot.start_time < lunch_end_time and 
                                            time_slot.end_time > lunch_start_time):
                            continue
                            
                        # Try each room
                        for room_index in range(len(self.rooms)):
                            room_id = self.rooms[room_index]
                            
                            # Check for room conflicts
                            room_conflict = False
                            if room_id in room_time_slots:
                                for used_slot in room_time_slots[room_id]:
                                    if time_slot.overlaps(used_slot):
                                        room_conflict = True
                                        break
                            
                            # Check for teacher conflicts
                            teacher_conflict = False
                            if course.teacher_id in teacher_time_slots:
                                for used_slot in teacher_time_slots[course.teacher_id]:
                                    if time_slot.overlaps(used_slot):
                                        teacher_conflict = True
                                        break
                                
                                # Check consecutive class limit
                                if len(teacher_time_slots[course.teacher_id]) >= consecutive_limit:
                                    teacher_conflict = True
                            
                            # If no conflicts found, use this time slot and room
                            if not room_conflict and not teacher_conflict:
                                schedule.append(Schedule(
                                    course_id=course.course_id,
                                    room_id=room_id,
                                    time_slot=time_slot,
                                    teacher_id=course.teacher_id
                                ))
                                
                                # Update tracking dictionaries
                                if room_id not in room_time_slots:
                                    room_time_slots[room_id] = []
                                room_time_slots[room_id].append(time_slot)
                                
                                if course.teacher_id not in teacher_time_slots:
                                    teacher_time_slots[course.teacher_id] = []
                                teacher_time_slots[course.teacher_id].append(time_slot)
                                
                                found_valid_slot = True
                                break
                        
                        if found_valid_slot:
                            break
                    
                    # If no valid slot found, assign randomly
                    if not found_valid_slot:
                        time_slot = random.choice(self.time_slots)
                        room_id = random.choice(self.rooms)
                        
                        schedule.append(Schedule(
                            course_id=course.course_id,
                            room_id=room_id,
                            time_slot=time_slot,
                            teacher_id=course.teacher_id
                        ))
                
                population.append(schedule)
                
            # 3. Teacher-optimized schedules (20% of population)
            # This strategy tries to group each teacher's courses together
            # in suitable time slots respecting break times
            teacher_count = int(self.population_size * 0.2)
            for _ in range(teacher_count):
                # Group courses by teacher
                teacher_courses = {}
                for course in courses:
                    if course.teacher_id not in teacher_courses:
                        teacher_courses[course.teacher_id] = []
                    teacher_courses[course.teacher_id].append(course)
                
                schedule = []
                
                # Create tracking dictionaries
                room_time_slots = {}  # room_id -> list of assigned time slots
                
                # Process each teacher's courses
                for teacher_id, teacher_course_list in teacher_courses.items():
                    # Sort time slots to get consecutive blocks
                    sorted_time_slots = sorted(self.time_slots, 
                                               key=lambda ts: (ts.start_time.hour, ts.start_time.minute))
                    
                    # Try to assign courses to consecutive time slots
                    assigned_time_slots = []
                    for course in teacher_course_list:
                        # Only assign up to the consecutive limit
                        if len(assigned_time_slots) >= consecutive_limit:
                            # Start a new block after a gap
                            assigned_time_slots = []
                        
                        # Find suitable time slot and room
                        found_valid_slot = False
                        for time_slot in sorted_time_slots:
                            # Skip lunch hour if configured
                            if avoid_lunch and (time_slot.start_time < lunch_end_time and 
                                                time_slot.end_time > lunch_start_time):
                                continue
                                
                            # Skip if this time slot overlaps with already assigned slots for this teacher
                            time_conflict = False
                            for used_slot in assigned_time_slots:
                                if time_slot.overlaps(used_slot):
                                    time_conflict = True
                                    break
                            
                            if time_conflict:
                                continue
                            
                            # Find a room without conflicts
                            for room_id in self.rooms:
                                # Check room conflicts
                                room_conflict = False
                                if room_id in room_time_slots:
                                    for used_slot in room_time_slots[room_id]:
                                        if time_slot.overlaps(used_slot):
                                            room_conflict = True
                                            break
                                
                                if not room_conflict:
                                    # Add to schedule
                                    schedule.append(Schedule(
                                        course_id=course.course_id,
                                        room_id=room_id,
                                        time_slot=time_slot,
                                        teacher_id=teacher_id
                                    ))
                                    
                                    # Update tracking
                                    assigned_time_slots.append(time_slot)
                                    if room_id not in room_time_slots:
                                        room_time_slots[room_id] = []
                                    room_time_slots[room_id].append(time_slot)
                                    
                                    found_valid_slot = True
                                    break
                        
                        if found_valid_slot:
                            break
                        
                    # If no valid slot found, assign randomly
                    if not found_valid_slot:
                        time_slot = random.choice(self.time_slots)
                        room_id = random.choice(self.rooms)
                        
                        schedule.append(Schedule(
                            course_id=course.course_id,
                            room_id=room_id,
                            time_slot=time_slot,
                            teacher_id=teacher_id
                        ))
                
                population.append(schedule)
                
            # 4. Student-optimized schedules (10% of population)
            # This strategy tries to minimize student conflicts
            student_count = self.population_size - random_count - dispersed_count - teacher_count
            for _ in range(student_count):
                schedule = []
                
                # Sort courses by number of enrolled students (descending)
                # Courses with more students get priority scheduling
                course_student_counts = {}
                for course in courses:
                    course_student_counts[course.course_id] = 0
                    for student_id, enrolled_courses in self.student_course_map.items():
                        if course.course_id in enrolled_courses:
                            course_student_counts[course.course_id] += 1
                
                # Sort courses by enrollment count (descending)
                sorted_courses = sorted(courses, 
                                        key=lambda c: course_student_counts.get(c.course_id, 0),
                                        reverse=True)
                
                # Create tracking dictionaries
                room_time_slots = {}  # room_id -> list of assigned time slots
                teacher_time_slots = {}  # teacher_id -> list of assigned time slots
                student_time_slots = {}  # student_id -> list of assigned time slots
                
                # Assign courses
                for course in sorted_courses:
                    # Find a time slot with minimal student conflicts
                    best_slot = None
                    best_room = None
                    min_conflicts = float('inf')
                    
                    for time_slot in self.time_slots:
                        # Skip lunch hour if configured
                        if avoid_lunch and (time_slot.start_time < lunch_end_time and 
                                            time_slot.end_time > lunch_start_time):
                            continue
                        
                        # Check teacher conflicts
                        teacher_conflict = False
                        if course.teacher_id in teacher_time_slots:
                            for used_slot in teacher_time_slots[course.teacher_id]:
                                if time_slot.overlaps(used_slot):
                                    teacher_conflict = True
                                    break
                        
                        if teacher_conflict:
                            continue
                        
                        # Find a suitable room
                        for room_id in self.rooms:
                            # Check room conflicts
                            room_conflict = False
                            if room_id in room_time_slots:
                                for used_slot in room_time_slots[room_id]:
                                    if time_slot.overlaps(used_slot):
                                        room_conflict = True
                                        break
                            
                            if room_conflict:
                                continue
                            
                            # Count student conflicts for this course in this time slot
                            student_conflicts = 0
                            for student_id, enrolled_courses in self.student_course_map.items():
                                # Make sure we're comparing course_id (string) with other course_ids in enrolled_courses
                                if course.course_id in enrolled_courses:
                                    # Check if this student has another class at this time
                                    if student_id in student_time_slots:
                                        for used_slot in student_time_slots[student_id]:
                                            if time_slot.overlaps(used_slot):
                                                student_conflicts += 1
                                                break
                            
                            # Update best slot if this one has fewer conflicts
                            if student_conflicts < min_conflicts:
                                min_conflicts = student_conflicts
                                best_slot = time_slot
                                best_room = room_id
                        
                        # Use the best slot if found, otherwise assign randomly
                        if best_slot and best_room:
                            schedule.append(Schedule(
                                course_id=course.course_id,
                                room_id=best_room,
                                time_slot=best_slot,
                                teacher_id=course.teacher_id
                            ))
                            
                            # Update tracking
                            if best_room not in room_time_slots:
                                room_time_slots[best_room] = []
                            room_time_slots[best_room].append(best_slot)
                            
                            if course.teacher_id not in teacher_time_slots:
                                teacher_time_slots[course.teacher_id] = []
                            teacher_time_slots[course.teacher_id].append(best_slot)
                            
                            # Update student time slots - using course_id string
                            for student_id, enrolled_courses in self.student_course_map.items():
                                if course.course_id in enrolled_courses:
                                    if student_id not in student_time_slots:
                                        student_time_slots[student_id] = []
                                    student_time_slots[student_id].append(best_slot)
                        else:
                            # Random assignment if no good slot found
                            time_slot = random.choice(self.time_slots)
                            room_id = random.choice(self.rooms)
                            
                            schedule.append(Schedule(
                                course_id=course.course_id,
                                room_id=room_id,
                                time_slot=time_slot,
                                teacher_id=course.teacher_id
                            ))
                    
                    population.append(schedule)

            # Track best solution across multiple restarts
            overall_best_fitness = 0
            overall_best_schedule = None
            stagnation_limit = 100  # Increased stagnation limit
            max_attempts = 5  # Increased number of attempts
            
            for attempt in range(max_attempts):
                best_fitness = 0
                generations_without_improvement = 0
                best_schedule = None
                current_population = population.copy()
                
                # Run genetic algorithm
                for generation in range(1000):  # Max generations per attempt
                    # Evaluate fitness 
                    fitness_scores = [(self.fitness(schedule), schedule) 
                                    for schedule in current_population]
                    fitness_scores.sort(reverse=True)  # Sort by fitness
                    
                    current_best_fitness = fitness_scores[0][0]
                    if current_best_fitness > best_fitness:
                        best_fitness = current_best_fitness
                        best_schedule = fitness_scores[0][1]
                        generations_without_improvement = 0
                        
                        # Log progress every 50 generations
                        if generation % 50 == 0:
                            conflict_count = self.count_conflicts(best_schedule)
                            print(f"Attempt {attempt+1}, Generation {generation}: Best fitness = {best_fitness:.4f}, Conflicts = {conflict_count:.2f}")
                    else:
                        generations_without_improvement += 1
                    
                    # Early stopping if no improvement for a while or if solution is near-perfect
                    if generations_without_improvement >= stagnation_limit or best_fitness >= 0.99:
                        break
                    
                    # Create next generation
                    new_population = []
                    
                    # Elitism: keep best performers (10-15% depending on fitness)
                    elite_size = max(2, int(self.population_size * (0.1 + best_fitness * 0.05)))
                    new_population.extend([schedule for _, schedule in fitness_scores[:elite_size]])
                    
                    # Generate rest of population
                    while len(new_population) < self.population_size:
                        # Tournament selection with variable size based on generation
                        tournament_size = max(3, min(8, 3 + generation // 100))
                        
                        # Select parents
                        tournament = random.sample(fitness_scores, tournament_size)
                        parent1 = max(tournament, key=lambda x: x[0])[1]
                        tournament = random.sample(fitness_scores, tournament_size)
                        parent2 = max(tournament, key=lambda x: x[0])[1]
                        
                        # Crossover and mutation
                        child = self.crossover(parent1, parent2)
                        child = self.mutate(child)
                        new_population.append(child)
                    
                    current_population = new_population
                
                # After this attempt, update overall best if better
                if best_fitness > overall_best_fitness:
                    overall_best_fitness = best_fitness
                    overall_best_schedule = best_schedule
                    
                # If solution is very good, we can stop early
                if overall_best_fitness >= 0.98:
                    print(f"Found excellent solution with fitness {overall_best_fitness:.4f}, stopping early")
                    break
                    
                # For next attempt, seed the population with some good solutions
                if attempt < max_attempts - 1 and best_schedule is not None:
                    # Get fitness scores for the current population again
                    final_fitness_scores = [(self.fitness(schedule), schedule) 
                                           for schedule in current_population]
                    final_fitness_scores.sort(reverse=True)
                    
                    # Keep some of the best solutions from this attempt
                    keep_count = min(self.population_size // 4, len(final_fitness_scores))
                    best_solutions = [schedule for _, schedule in final_fitness_scores[:keep_count]]
                    
                    # Reset population for next attempt, but keep some good solutions
                    population = []
                    population.extend(best_solutions)
                    
                    # Create fresh course objects for new solutions
                    fresh_courses = []
                    for course in courses:
                        fresh_course = Course(
                            course_id=course.course_id,
                            name=course.name,
                            teacher_id=course.teacher_id
                        )
                        fresh_courses.append(fresh_course)
                    
                    # Fill the rest with new random solutions
                    while len(population) < self.population_size:
                        population.append(self.generate_random_schedule(fresh_courses))

            if overall_best_schedule is None:
                return []

            # Final verification of constraints and sorting
            final_schedule = sorted(overall_best_schedule, key=lambda x: (x.teacher_id, x.time_slot.start_time))
            conflict_count = self.count_conflicts(final_schedule)
            print(f"Final schedule generated with {conflict_count:.2f} weighted conflicts")
            
            return final_schedule

        except Exception as e:
            print(f"Error in genetic scheduling: {str(e)}")
            return []
