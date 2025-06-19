"""
Configuration module for academic timetable scheduling system.
Contains customizable variables for different universities/colleges.
"""
import json
import os
from typing import Dict, List, Any, Optional
import streamlit as st
from database import get_db, InstitutionSettingsModel

# Default configuration
DEFAULT_CONFIG = {
    # Institution information
    "institution": {
        "name": "Fast University Peshawar",
        "address": "FAST University, Peshawar Campus, Pakistan",
        "logo_path": None,  # Path to institution logo
        "academic_year": "2025-2026"
    },
    # Academic time settings
    "academic_time": {
        "start_hour": 8,  # Day starts at 8:00 AM
        "end_hour": 17,   # Day ends at 5:00 PM
        "class_duration": 1.5,  # Duration in hours
        "break_duration": 0.25,  # Break between classes in hours
        "working_days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    },
    # Room settings
    "rooms": {
        "max_room_capacity": 60,
        "room_types": ["Lecture Hall", "Laboratory", "Seminar Room", "Conference Room"],
        "default_room_capacity": 30
    },
    # Scheduling preferences
    "scheduling": {
        "avoid_lunch_hour": True,
        "lunch_hour_start": 12,
        "lunch_hour_end": 13,
        "consecutive_classes_limit": 3,
        "preferred_algorithm": "CSP",  # CSP or Genetic
        "allow_weekend_classes": False
    },
    # Department information
    "departments": [
        "Computer Science",
        "Electrical Engineering",
        "Mechanical Engineering",
        "Business Administration",
        "Mathematics"
    ],
    # PDF report settings
    "pdf_output": {
        "include_institution_header": True,
        "include_timestamp": True,
        "color_scheme": {
            "header_bg": "#D9E1F2",
            "alternate_row": "#F0F0F0"
        }
    }
}

CONFIG_FILE_PATH = "institution_config.json"

def load_config_from_file() -> Dict:
    """Load configuration from file or use defaults"""
    if os.path.exists(CONFIG_FILE_PATH):
        try:
            with open(CONFIG_FILE_PATH, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading configuration from file: {str(e)}")
            return DEFAULT_CONFIG
    return DEFAULT_CONFIG

def load_config_from_db() -> Dict:
    """Load configuration from database"""
    try:
        db = next(get_db())
        settings = db.query(InstitutionSettingsModel).all()
        
        if not settings:
            # If no settings found in database, return defaults or from file
            db.close()
            return load_config_from_file()
        
        # Construct config dictionary from database records
        config = {}
        
        # First pass: create the structure and process regular keys
        for setting in settings:
            section = setting.section
            key = setting.key
            value = setting.parsed_value
            
            # Initialize the section if not present
            if section not in config:
                # Check if this might be a list section
                if key == "_complete_list":
                    config[section] = value  # This is a list stored as JSON
                    continue
                else:
                    config[section] = {}
            
            # Skip the special list marker on first pass
            if key == "_complete_list":
                continue
            
            # Add the value to the config
            if isinstance(config[section], dict):
                config[section][key] = value
        
        # Second pass: replace any dictionaries with lists if we have _complete_list
        for setting in settings:
            if setting.key == "_complete_list":
                config[setting.section] = setting.parsed_value
        
        db.close()
        return config
    except Exception as e:
        print(f"Error loading configuration from database: {str(e)}")
        return load_config_from_file()

def load_config() -> Dict:
    """Load configuration with database priority, then file, then defaults"""
    db_config = load_config_from_db()
    
    # If db_config is missing any sections or keys from DEFAULT_CONFIG, add them
    for section, section_values in DEFAULT_CONFIG.items():
        if section not in db_config:
            db_config[section] = section_values
        else:
            # Handle both dictionary and list types for section values
            if isinstance(section_values, dict) and isinstance(db_config[section], dict):
                for key, value in section_values.items():
                    if key not in db_config[section]:
                        db_config[section][key] = value
            # For lists, keep the database version as is
    
    return db_config

def save_config(config: Dict) -> bool:
    """Save configuration to file and database"""
    file_success = save_config_to_file(config)
    db_success = save_config_to_db(config)
    return file_success and db_success

def save_config_to_file(config: Dict) -> bool:
    """Save configuration to file"""
    try:
        with open(CONFIG_FILE_PATH, 'w') as f:
            json.dump(config, f, indent=4)
        return True
    except Exception as e:
        print(f"Error saving configuration to file: {str(e)}")
        return False

def save_config_to_db(config: Dict) -> bool:
    """Save configuration to database"""
    try:
        db = next(get_db())
        
        # Clear existing settings
        db.query(InstitutionSettingsModel).delete()
        db.commit()
        
        # Add new settings
        for section, section_values in config.items():
            if isinstance(section_values, dict):
                # For dictionary sections
                for key, value in section_values.items():
                    # Convert complex objects to JSON
                    if isinstance(value, (dict, list)):
                        value_str = json.dumps(value)
                    else:
                        value_str = str(value)
                    
                    setting = InstitutionSettingsModel(
                        section=section,
                        key=key,
                        value=value_str
                    )
                    db.add(setting)
            elif isinstance(section_values, list):
                # For list sections, store with array index as key
                for i, value in enumerate(section_values):
                    # Convert to string
                    value_str = str(value)
                    
                    setting = InstitutionSettingsModel(
                        section=section,
                        key=str(i),
                        value=value_str
                    )
                    db.add(setting)
                
                # Also store the full list as JSON
                list_setting = InstitutionSettingsModel(
                    section=section,
                    key="_complete_list",
                    value=json.dumps(section_values)
                )
                db.add(list_setting)
        
        db.commit()
        db.close()
        return True
    except Exception as e:
        print(f"Error saving configuration to database: {str(e)}")
        return False

def get_config_value(section: str, key: str, default: Any = None) -> Any:
    """Get a specific configuration value"""
    config = load_config()
    try:
        return config[section][key]
    except (KeyError, TypeError):
        return default

def set_config_value(section: str, key: str, value: Any) -> bool:
    """Set a specific configuration value"""
    config = load_config()
    if section not in config:
        config[section] = {}
    config[section][key] = value
    return save_config(config)
