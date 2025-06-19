# Academic Timetable Scheduler - Technology Stack

## Core Technologies

### Backend

| Technology      | Version      | Purpose                                     |
|-----------------|--------------|---------------------------------------------|
| Python          | 3.8+         | Primary programming language                |
| SQLite          | 3            | Database for storing application data       |
| SQLAlchemy      | 2.0.39       | ORM for database operations                 |

### Frontend

| Technology      | Version      | Purpose                                     |
|-----------------|--------------|---------------------------------------------|
| Streamlit       | 1.44.0       | Web framework for building the UI           |
| HTML/CSS        | -            | Custom styling for Streamlit components     |

## Algorithms

| Algorithm Type                   | Implementation      | Purpose                                     |
|----------------------------------|---------------------|---------------------------------------------|
| Genetic Algorithm                | Custom Python       | Evolutionary approach to schedule optimization |
| Constraint Satisfaction Problem  | Custom Python       | Rule-based approach to schedule generation |

## Data Processing Libraries

| Library        | Version      | Purpose                                     |
|----------------|--------------|---------------------------------------------|
| Pandas         | 2.2.3        | Data manipulation and analysis              |
| NumPy          | 1.26.3       | Numerical operations and array handling     |
| OpenPyXL       | 3.1.5        | Excel file reading and writing              |
| XlsxWriter     | 3.2.2        | Enhanced Excel file generation              |

## File Generation Libraries

| Library        | Version      | Purpose                                     |
|----------------|--------------|---------------------------------------------|
| FPDF           | 1.7.2        | PDF document generation                     |
| ReportLab      | 4.3.1        | Advanced PDF rendering                      |
| Matplotlib     | 3.8.3        | Data visualization (for potential enhancements) |
| Pillow (PIL)   | 10.2.0       | Image processing for PDF and UI             |

## System Architecture

### Data Layer
- **SQLite Database**: Stores all application data using SQLAlchemy ORM
- **JSON Configuration**: Stores institution-specific settings
- **Excel Templates**: Used for data import/export

### Business Logic Layer
- **Scheduling Algorithms**: Genetic algorithm and CSP implementation
- **Data Validators**: Input validation and relationship enforcement
- **Service Modules**: Core functionalities separated into modules

### Presentation Layer
- **Streamlit UI**: Interactive web interface
- **PDF Reports**: Schedule visualization and printing
- **Excel Export**: Data sharing and backup

## Development Tools

| Tool           | Purpose                                     |
|----------------|---------------------------------------------|
| Git            | Version control                             |
| Python Type Hints | Code documentation and static analysis    |
| Dataclasses    | Clean data modeling and serialization       |

## Deployment Options

| Option         | Technology                                  |
|----------------|---------------------------------------------|
| Local          | Direct Python execution                     |
| Server         | Streamlit server with optional proxy        |
| Cloud          | Streamlit Cloud, PaaS services             |

## File Structure

```
├── app.py                 # Main application entry point
├── models.py              # Core data models (dataclasses)
├── database.py            # Database models and connection
├── scheduler.py           # CSP scheduling algorithm
├── genetic_scheduler.py   # Genetic algorithm implementation
├── utils.py               # Utility functions
├── excel_processor.py     # Excel file handling
├── pdf_generator.py       # PDF generation
├── institution_settings.py # Institution configuration
├── config.py              # Configuration management
├── timetable.db           # SQLite database
├── requirements.txt       # Package dependencies
└── institution_config.json # Configuration file
```

## Performance Considerations

- **Time Complexity**: Genetic algorithm runs in O(G * P * C²) time where G is generations, P is population size, and C is course count
- **Space Complexity**: O(P * C) for genetic algorithm population storage
- **Database Performance**: Indexed lookups for teacher/course/student relations
- **Optimization Techniques**: Multiple algorithm restart, intelligent mutation, conflict-aware crossover

## Security Aspects

- **Database**: Local SQLite with no network exposure
- **User Data**: All data stored locally without external transmission
- **Configuration**: Sensitive settings stored in configuration files

## Extension Points

The application is designed to be extended in several ways:

1. **New Algorithms**: Additional scheduling approaches can be implemented
2. **UI Customization**: Streamlit components can be modified or extended
3. **Import/Export**: Additional file formats can be supported
4. **Visualization**: Enhanced schedule visualization options
5. **Additional Constraints**: New scheduling rules and requirements