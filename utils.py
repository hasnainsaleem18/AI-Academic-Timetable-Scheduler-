from typing import List
from datetime import time, timedelta
from models import TimeSlot
from config import get_config_value

def generate_time_slots() -> List[TimeSlot]:
    """Generate time slots for a day based on configuration"""
    time_slots = []
    
    # Get configuration values
    start_hour = get_config_value("academic_time", "start_hour", 8)
    end_hour = get_config_value("academic_time", "end_hour", 17)
    class_duration = get_config_value("academic_time", "class_duration", 1.5)  # in hours
    break_duration = get_config_value("academic_time", "break_duration", 0.25)  # in hours
    
    # Get lunch hour settings to potentially avoid those slots
    avoid_lunch = get_config_value("scheduling", "avoid_lunch_hour", False)
    lunch_start = get_config_value("scheduling", "lunch_hour_start", 12)
    lunch_end = get_config_value("scheduling", "lunch_hour_end", 13)
    
    # Convert durations to minutes
    class_minutes = int(class_duration * 60)
    break_minutes = int(break_duration * 60)
    
    # Convert hours to datetime.time objects
    current_time = time(start_hour, 0)
    end_time = time(end_hour, 0)
    lunch_start_time = time(lunch_start, 0)
    lunch_end_time = time(lunch_end, 0)
    
    # Generate time slots
    while current_time < end_time:
        # Calculate end time for this slot
        hours, minutes = divmod(current_time.hour * 60 + current_time.minute + class_minutes, 60)
        slot_end_time = time(int(hours), int(minutes))
        
        # Check if this slot overlaps with lunch hour (if avoiding lunch hours)
        lunch_overlap = False
        if avoid_lunch:
            # If slot starts before lunch ends and ends after lunch starts, it overlaps
            if current_time < lunch_end_time and slot_end_time > lunch_start_time:
                lunch_overlap = True
                
                # If we're avoiding lunch, skip this slot
                hours, minutes = divmod(lunch_end_time.hour * 60 + lunch_end_time.minute, 60)
                current_time = time(int(hours), int(minutes))
                continue
        
        # Only add the time slot if it ends before or at the overall end time
        if slot_end_time <= end_time:
            time_slots.append(TimeSlot(current_time, slot_end_time))
        
        # Move to next slot start time (including break)
        hours, minutes = divmod(current_time.hour * 60 + current_time.minute + class_minutes + break_minutes, 60)
        current_time = time(int(hours), int(minutes))
    
    return time_slots

def format_time(t: time) -> str:
    """Format time object to user-friendly string"""
    if t is None:
        return "N/A"
    
    hour = t.hour
    minute = t.minute
    
    # 24-hour format
    return f"{hour:02d}:{minute:02d}"

def parse_time(time_str: str) -> time:
    """Parse time string to time object"""
    try:
        if ':' in time_str:
            hour, minute = map(int, time_str.split(':'))
            return time(hour, minute)
        else:
            # If only hour is provided
            return time(int(time_str), 0)
    except:
        # Return a default time rather than None to maintain type safety
        return time(0, 0)
