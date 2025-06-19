# Genetic Algorithm Developer Guide

## Overview

The genetic algorithm implementation in `genetic_scheduler.py` uses evolutionary principles to generate optimal academic schedules. It starts with a population of potential schedules, evaluates their fitness, and iteratively improves them through selection, crossover, and mutation operations.

## Key Components

1. **Population Initialization**: Creates an initial set of schedules using multiple strategies.

2. **Fitness Evaluation**: Assesses schedule quality based on constraint violations.

3. **Selection**: Chooses better schedules for reproduction using tournament selection.

4. **Crossover**: Combines two parent schedules to create offspring.

5. **Mutation**: Introduces random changes to schedules to explore new solutions.

6. **Elitism**: Preserves the best schedules across generations.

## Algorithm Flow

1. Initialize a diverse population of schedules using multiple strategies:
   - Random schedules with basic conflict avoidance (40%)
   - Time-dispersed schedules (30%)
   - Teacher-optimized schedules (20%)
   - Student-optimized schedules (10%)

2. For each generation:
   - Evaluate fitness of all schedules
   - Select the best schedules for reproduction
   - Create new schedules through crossover and mutation
   - Replace the old population with the new one

3. The algorithm runs multiple attempts with different starting populations and returns the best overall schedule.

## Class: GeneticScheduler

### Constructor Parameters

- `population_size` (default: 100): Number of schedules in each generation
- `mutation_rate` (default: 0.2): Probability of mutation for each schedule
- `num_rooms` (default: None): Number of rooms available
- `student_conflict_weight` (default: 3.0): Weight for student conflicts in fitness calculation

### Key Methods

#### set_student_enrollments(student_courses)

- **Input**: Dictionary mapping student IDs to sets of course IDs
- **Output**: None
- **Purpose**: Sets student enrollment data for conflict detection
- **Code**:

```python
def set_student_enrollments(self, student_courses: Dict[str, Set[str]]):
    """Set student course enrollments for fitness calculation
    
    Args:
        student_courses: A dictionary mapping student IDs to sets of course IDs
    """
    self.student_course_map = student_courses
```

#### generate_random_schedule(courses)

- **Input**: List of Course objects
- **Output**: List of Schedule objects
- **Purpose**: Creates a random schedule with basic conflict avoidance
- **Algorithm**:
  - Shuffles courses randomly
  - For each course, tries to find a conflict-free room and time slot
  - If no conflict-free slot is found after 20 attempts, assigns anyway
- **Key Code**:

```python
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
                # Update tracking dictionaries and add to schedule
                # ...
                found_valid_slot = True
                break
        
        # If no valid slot found, assign anyway
        if not found_valid_slot:
            # ...
```

#### count_conflicts(schedule)

- **Input**: List of Schedule objects
- **Output**: Float (weighted conflict count)
- **Purpose**: Counts and weights various types of conflicts
- **Conflicts Checked**:
  - Room conflicts (same room, overlapping time)
  - Teacher conflicts (same teacher, overlapping time)
  - Student conflicts (same student, overlapping time)
  - Lunch hour conflicts
  - Working hours conflicts
  - Teacher workload conflicts
  - Insufficient break time conflicts
- **Key Code**:

```python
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
        # ...
        
        # Process pairwise conflicts
        for slot2 in schedule[i+1:]:
            # 3. Room conflict: Same room, overlapping time (hard constraint)
            if (slot1.room_id == slot2.room_id and 
                slot1.time_slot.overlaps(slot2.time_slot)):
                conflicts += 10  # High penalty for room conflicts
            
            # 4. Teacher conflict: Same teacher, overlapping time (hard constraint)
            # ...
            
            # 5. Student conflicts (soft constraint - configurable priority)
            # ...
    
    # 7. Check lunch hour restrictions (medium priority)
    # ...
    
    # 8. Teacher workload conflict - too many classes (medium priority)
    # ...
    
    # 9. Check for insufficient breaks between classes (soft constraint)
    # ...
            
    return conflicts
```

#### fitness(schedule)

- **Input**: List of Schedule objects
- **Output**: Float (fitness score, higher is better)
- **Purpose**: Converts conflict count to fitness score
- **Formula**: `1 / (1 + conflicts * conflicts * 0.1)`
- **Code**:

```python
def fitness(self, schedule: List[Schedule]) -> float:
    """Calculate fitness score (lower is better)"""
    conflicts = self.count_conflicts(schedule)
    # Exponential decay for conflicts to more heavily penalize them
    return 1 / (1 + conflicts * conflicts * 0.1)  # Avoid division by zero
```

#### crossover(parent1, parent2)

- **Input**: Two parent schedules (Lists of Schedule objects)
- **Output**: Child schedule (List of Schedule objects)
- **Purpose**: Creates new schedule by combining two parent schedules
- **Strategies**:
  - Uniform crossover (30% chance): Randomly selects each course from either parent
  - Conflict-aware crossover (50% chance): Takes the less conflicted assignment for each course
  - Traditional single-point crossover (20% chance): Takes first part from parent1, second from parent2
- **Key Code**:

```python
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
        # ...
        
    # Approach 2: Conflict-aware crossover (50% chance)
    elif random.random() < 0.5:
        # Calculate conflicts for each course in both parents
        # ...
        
        # Take the schedule with fewer conflicts for each course
        # ...
        
    # Approach 3: Traditional single-point crossover (20% chance)
    else:
        # ...
```

#### mutate(schedule)

- **Input**: Schedule (List of Schedule objects)
- **Output**: Mutated schedule
- **Purpose**: Introduces random changes to a schedule
- **Strategies**:
  - Adaptive mutation rate based on current fitness
  - Prioritizes mutating high-conflict items
  - Intelligent mutation for high-conflict items (tries to find conflict-free assignments)
  - Simple random mutation for low-conflict items
- **Key Code**:

```python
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
        # ...
            
        # Check teacher conflicts
        # ...
                    
        # Check student conflicts
        # ...
                    
        item_conflicts.append((conflicts, i))
    
    # Sort by conflict count (highest first)
    item_conflicts.sort(reverse=True)
    
    # Apply mutations with higher probability to problematic slots
    for conflict_score, idx in item_conflicts:
        # Higher conflict scores have higher mutation probability
        mutation_probability = min(1.0, adaptive_mutation_rate * (1 + conflict_score/3))
        
        if random.random() < mutation_probability:
            # For high conflict items, try to find a better assignment
            if conflict_score > 5:
                # Intelligent fix for significant conflicts
                # ...
            else:
                # For low conflict items, just apply normal mutation
                # ...
                    
    return schedule
```

#### generate_schedule(courses, teachers)

- **Input**: List of Course objects, Dictionary of Teacher objects
- **Output**: Optimized schedule (List of Schedule objects)
- **Purpose**: Main method that runs the genetic algorithm
- **Algorithm**:
  - Creates diverse initial population
  - Runs multiple attempts with different starting conditions
  - For each attempt, runs multiple generations with selection, crossover, and mutation
  - Returns the best schedule found across all attempts
- **Key Code**:

```python
def generate_schedule(self, courses: List[Course], teachers: Dict[str, Teacher]) -> List[Schedule]:
    """Generate a schedule using genetic algorithm with enhanced optimization"""
    if not courses:
        print("Error: No courses provided")
        return []
    
    # Validate course objects
    # ...

    try:
        # Initialize a more diverse population with multiple initialization strategies
        population = []
        
        # 1. Completely random schedules but with conflict avoidance (40% of population)
        # ...
            
        # 2. Time-dispersed schedules (30% of population)
        # ...
            
        # 3. Teacher-optimized schedules (20% of population)
        # ...
            
        # 4. Student-optimized schedules (10% of population)
        # ...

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
                # ...
                
                # Early stopping if no improvement for a while or if solution is near-perfect
                # ...
                
                # Create next generation
                new_population = []
                
                # Elitism: keep best performers
                # ...
                
                # Generate rest of population
                # Selection, crossover, mutation
                # ...
                
                current_population = new_population
            
        # After this attempt, update overall best if better
        # ...
            
        # If solution is very good, we can stop early
        # ...
            
        # For next attempt, seed the population with some good solutions
        # ...

    # Final verification of constraints and sorting
    final_schedule = sorted(overall_best_schedule, key=lambda x: (x.teacher_id, x.time_slot.start_time))
    conflict_count = self.count_conflicts(final_schedule)
    print(f"Final schedule generated with {conflict_count:.2f} weighted conflicts")
    
    return final_schedule

except Exception as e:
    print(f"Error in genetic scheduling: {str(e)}")
    return []
```

## Optimization Techniques

1. **Diverse Population Initialization**:
   - Uses multiple strategies to create a diverse initial population
   - Prioritizes different constraints in different initialization strategies

2. **Adaptive Parameters**:
   - Mutation rate increases for poor solutions
   - Tournament size increases in later generations

3. **Multi-strategy Crossover**:
   - Uses different crossover strategies with different probabilities
   - Conflict-aware crossover specifically targets reducing conflicts

4. **Intelligent Mutation**:
   - Focuses mutation on high-conflict items
   - Attempts to find conflict-free assignments for problematic slots

5. **Multiple Restart Strategy**:
   - Runs multiple attempts with different starting populations
   - Seeds new attempts with best solutions from previous attempts

6. **Early Stopping**:
   - Stops when no improvement is seen for a number of generations
   - Stops early if an excellent solution is found

## Libraries Used

- `random`: For randomization in genetic algorithm
- `typing`: For type hints (List, Dict, Set, Tuple)
- `datetime`: For time handling
- `models`: For data model definitions
- `utils`: For utility functions
- `config`: For configuration management

## Dependencies

The genetic algorithm implementation depends on:
- `models.py`: For data models (Course, Teacher, TimeSlot, Schedule)
- `utils.py`: For time slot generation
- `config.py`: For configuration values

## Example Usage

```python
from genetic_scheduler import GeneticScheduler
from models import Course, Teacher

# Create scheduler instance
scheduler = GeneticScheduler(population_size=100, mutation_rate=0.2, num_rooms=5)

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
