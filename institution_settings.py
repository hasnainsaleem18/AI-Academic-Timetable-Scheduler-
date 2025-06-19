import streamlit as st
import json
from database import get_db, InstitutionSettingsModel
from config import load_config, save_config, DEFAULT_CONFIG, load_config_from_db

def show_institution_settings():
    """Display and manage institution-specific settings"""
    st.title("Institution Settings")
    
    # Load current configuration
    config = load_config()
    
    # Create tabs for different setting categories
    tabs = st.tabs([
        "Institution Info", 
        "Academic Time", 
        "Room Settings", 
        "Scheduling Options",
        "Departments",
        "PDF Output"
    ])
    
    # Institution Info Tab
    with tabs[0]:
        st.subheader("Institution Information")
        
        # Institution name
        institution_name = st.text_input(
            "Institution Name", 
            value=config["institution"]["name"]
        )
        
        # Address
        institution_address = st.text_input(
            "Institution Address", 
            value=config["institution"]["address"]
        )
        
        # Academic year
        academic_year = st.text_input(
            "Academic Year", 
            value=config["institution"]["academic_year"]
        )
        
        # Logo path
        logo_path = st.text_input(
            "Logo Path (optional)", 
            value=config["institution"]["logo_path"] if config["institution"]["logo_path"] else ""
        )
        
        # Update institution section
        config["institution"]["name"] = institution_name
        config["institution"]["address"] = institution_address
        config["institution"]["academic_year"] = academic_year
        config["institution"]["logo_path"] = logo_path if logo_path else None
    
    # Academic Time Tab
    with tabs[1]:
        st.subheader("Academic Time Settings")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Start and end hours
            start_hour = st.number_input(
                "Day Start Hour (24h format)", 
                min_value=6, 
                max_value=12, 
                value=config["academic_time"]["start_hour"]
            )
            
            end_hour = st.number_input(
                "Day End Hour (24h format)", 
                min_value=13, 
                max_value=22, 
                value=config["academic_time"]["end_hour"]
            )
        
        with col2:
            # Class and break duration
            class_duration = st.number_input(
                "Class Duration (hours)", 
                min_value=0.5, 
                max_value=3.0, 
                value=config["academic_time"]["class_duration"],
                step=0.5,
                format="%.1f"
            )
            
            break_duration = st.number_input(
                "Break Between Classes (minutes)", 
                min_value=0, 
                max_value=30, 
                value=int(config["academic_time"]["break_duration"] * 60),
                step=5
            )
        
        # Working days
        all_days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        selected_days = st.multiselect(
            "Working Days",
            options=all_days,
            default=config["academic_time"]["working_days"]
        )
        
        # Update academic time section
        config["academic_time"]["start_hour"] = start_hour
        config["academic_time"]["end_hour"] = end_hour
        config["academic_time"]["class_duration"] = class_duration
        config["academic_time"]["break_duration"] = break_duration / 60  # Convert to hours
        config["academic_time"]["working_days"] = selected_days
    
    # Room Settings Tab
    with tabs[2]:
        st.subheader("Room Settings")
        
        # Room capacity
        max_capacity = st.number_input(
            "Maximum Room Capacity", 
            min_value=20, 
            max_value=500, 
            value=config["rooms"]["max_room_capacity"]
        )
        
        default_capacity = st.number_input(
            "Default Room Capacity", 
            min_value=20, 
            max_value=max_capacity, 
            value=min(config["rooms"]["default_room_capacity"], max_capacity)
        )
        
        # Room types
        room_types_str = st.text_area(
            "Room Types (one per line)",
            value="\n".join(config["rooms"]["room_types"])
        )
        room_types = [rt.strip() for rt in room_types_str.split("\n") if rt.strip()]
        
        # Update room settings
        config["rooms"]["max_room_capacity"] = max_capacity
        config["rooms"]["default_room_capacity"] = default_capacity
        config["rooms"]["room_types"] = room_types
    
    # Scheduling Options Tab
    with tabs[3]:
        st.subheader("Scheduling Options")
        
        # Lunch hour settings
        avoid_lunch = st.checkbox(
            "Avoid Scheduling During Lunch Hour", 
            value=config["scheduling"]["avoid_lunch_hour"]
        )
        
        col1, col2 = st.columns(2)
        
        with col1:
            lunch_start = st.number_input(
                "Lunch Hour Start", 
                min_value=11, 
                max_value=14, 
                value=config["scheduling"]["lunch_hour_start"]
            )
        
        with col2:
            lunch_end = st.number_input(
                "Lunch Hour End", 
                min_value=lunch_start + 1, 
                max_value=15, 
                value=max(config["scheduling"]["lunch_hour_end"], lunch_start + 1)
            )
        
        # Other scheduling preferences
        consecutive_limit = st.number_input(
            "Maximum Consecutive Classes", 
            min_value=1, 
            max_value=6, 
            value=config["scheduling"]["consecutive_classes_limit"]
        )
        
        preferred_algorithm = st.selectbox(
            "Preferred Scheduling Algorithm",
            options=["CSP", "Genetic"],
            index=0 if config["scheduling"]["preferred_algorithm"] == "CSP" else 1
        )
        
        weekend_classes = st.checkbox(
            "Allow Weekend Classes", 
            value=config["scheduling"]["allow_weekend_classes"]
        )
        
        # Update scheduling settings
        config["scheduling"]["avoid_lunch_hour"] = avoid_lunch
        config["scheduling"]["lunch_hour_start"] = lunch_start
        config["scheduling"]["lunch_hour_end"] = lunch_end
        config["scheduling"]["consecutive_classes_limit"] = consecutive_limit
        config["scheduling"]["preferred_algorithm"] = preferred_algorithm
        config["scheduling"]["allow_weekend_classes"] = weekend_classes
    
    # Departments Tab
    with tabs[4]:
        st.subheader("Departments")
        
        # Department list
        departments_str = st.text_area(
            "Departments (one per line)",
            value="\n".join(config["departments"])
        )
        departments = [dept.strip() for dept in departments_str.split("\n") if dept.strip()]
        
        # Update departments
        config["departments"] = departments
    
    # PDF Output Tab
    with tabs[5]:
        st.subheader("PDF Report Settings")
        
        # Header options
        include_header = st.checkbox(
            "Include Institution Header", 
            value=config["pdf_output"]["include_institution_header"]
        )
        
        include_timestamp = st.checkbox(
            "Include Timestamp", 
            value=config["pdf_output"]["include_timestamp"]
        )
        
        # Color settings
        st.subheader("Color Settings")
        
        col1, col2 = st.columns(2)
        
        with col1:
            header_bg = st.color_picker(
                "Header Background Color", 
                value=config["pdf_output"]["color_scheme"]["header_bg"]
            )
        
        with col2:
            alternate_row = st.color_picker(
                "Alternate Row Color", 
                value=config["pdf_output"]["color_scheme"]["alternate_row"]
            )
        
        # Update PDF settings
        config["pdf_output"]["include_institution_header"] = include_header
        config["pdf_output"]["include_timestamp"] = include_timestamp
        config["pdf_output"]["color_scheme"]["header_bg"] = header_bg
        config["pdf_output"]["color_scheme"]["alternate_row"] = alternate_row
    
    # Display database status
    with st.expander("Database Status"):
        # Check if settings are stored in database
        settings_in_db = False
        db = next(get_db())
        try:
            settings_count = db.query(InstitutionSettingsModel).count()
            settings_in_db = settings_count > 0
            
            if settings_in_db:
                st.success(f"Settings are stored in the database ({settings_count} configuration items found)")
                
                # Add option to view raw settings
                if st.checkbox("View database settings"):
                    settings = db.query(InstitutionSettingsModel).all()
                    for setting in settings:
                        st.code(f"{setting.section}.{setting.key} = {setting.value}")
            else:
                st.warning("Settings are not yet stored in the database. Click 'Save Settings' to store them.")
        finally:
            db.close()
    
    col1, col2 = st.columns(2)
    
    # Save settings button
    with col1:
        if st.button("Save Settings", type="primary", use_container_width=True):
            success = save_config(config)
            if success:
                st.success("Settings saved successfully to database and file!")
                st.rerun()  # Refresh to show updated database status
            else:
                st.error("Error saving settings.")
    
    # Reset to defaults button
    with col2:
        if st.button("Reset to Defaults", use_container_width=True):
            confirm = st.warning("This will reset all settings to default values. Are you sure?")
            if confirm:
                success = save_config(DEFAULT_CONFIG)
                if success:
                    st.success("Settings reset to defaults.")
                    st.rerun()  # Refresh with default settings
                else:
                    st.error("Error resetting settings.")
