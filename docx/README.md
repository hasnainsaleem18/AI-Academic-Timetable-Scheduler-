# Academic Timetable Scheduling System

An advanced academic timetable scheduling system that uses intelligent genetic algorithms and constraint satisfaction problem (CSP) approaches to create optimized, conflict-free class schedules for educational institutions.

## Features

- **Multiple Scheduling Algorithms**: Choose between genetic algorithm and constraint satisfaction problem (CSP) approaches
- **Dynamic Institution Settings**: Configure your specific institution's requirements including working days, hours, break times, lunch periods, and more
- **Data Management**: Upload comprehensive data via Excel or add/edit entries manually
- **Excel Templates**: Generate Excel templates for easy data entry and import
- **PDF Export**: Generate and download PDF schedules for different views (general, teacher, student)
- **Sample Data Generation**: Create small or large test datasets with realistic Pakistani names and institutional context
- **Conflict Resolution**: Intelligent handling of various scheduling constraints like teacher availability, room usage, and student enrollments

## Getting Started

### Prerequisites

- Python 3.8 or higher
- Required libraries (installed automatically via requirements.txt):
  - streamlit
  - pandas
  - sqlalchemy
  - openpyxl
  - xlsxwriter
  - fpdf
  - reportlab

### Installation

1. Clone the repository or download the source code
2. Install required packages:
   ```
   pip install -r requirements.txt
   ```
3. Run the application:
   ```
   streamlit run app.py
   ```

## Usage Guide

### Institution Settings

First, configure your institution-specific settings:

1. Go to the **Institution Settings** page
2. Configure:
   - Institution information (name, address, etc.)
   - Academic time settings (working hours, class duration, etc.)
   - Room settings (capacity, types)
   - Scheduling options (lunch hours, algorithm preferences)
   - Departments
   - PDF report settings

### Data Management

Add your data using one of these methods:

1. **Excel Import**: Upload a pre-formatted Excel file with teachers, courses, students, and rooms
2. **Manual Entry**: Add teachers, courses, students, and room information directly in the interface
3. **Sample Data**: Generate sample data for testing using the provided utilities

### Schedule Generation

1. Choose an algorithm (Genetic or CSP)
2. Configure algorithm-specific parameters if needed
3. Set the number of rooms to use
4. Click "Generate New Schedule"
5. View the resulting schedule in the interface

### Schedule Views

The system provides multiple ways to view generated schedules:

1. **General View**: Complete schedule showing all classes
2. **Teacher View**: Schedule filtered for specific teachers
3. **Student View**: Schedule filtered for specific students
4. **PDF Download**: Export the schedule as a PDF file

## Algorithm Description

### Genetic Algorithm

The genetic algorithm uses evolutionary principles to optimize schedules:

1. **Initial Population**: Creates a diverse set of potential schedules using multiple strategies
2. **Fitness Evaluation**: Assesses schedules based on conflict count (lower is better)
3. **Selection**: Chooses better schedules for breeding new generations
4. **Crossover**: Combines good schedules to create potentially better ones
5. **Mutation**: Introduces random changes to avoid local optima
6. **Multiple Attempts**: Runs multiple algorithm instances to find the best solution

### Constraint Satisfaction Problem (CSP)

The CSP algorithm uses strict constraints to create valid schedules:

1. **Course Prioritization**: Sorts courses by enrollment and teacher workload
2. **Sequential Assignment**: Assigns each course to valid time slots and rooms
3. **Constraint Checking**: Validates against teacher conflicts, room conflicts, student conflicts, etc.
4. **Multi-pass Assignment**: Uses a second pass with relaxed constraints for difficult assignments

## Project Structure

- `app.py`: Main application file with Streamlit interface
- `models.py`: Data models for core entities (Teacher, Course, Student, etc.)
- `database.py`: Database models and connection management
- `scheduler.py`: CSP-based scheduling algorithm
- `genetic_scheduler.py`: Genetic algorithm implementation
- `utils.py`: Utility functions for time handling and other operations
- `excel_processor.py`: Excel file generation and processing
- `pdf_generator.py`: PDF report generation
- `institution_settings.py`: Institution-specific configuration management
- `config.py`: Configuration management utilities

## License

This project is open source and available under the MIT License.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.