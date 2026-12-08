# Academic Timetable Scheduler

A Streamlit app that builds a class timetable from teachers, courses, students and rooms, using either a priority-based constraint scheduler or a genetic algorithm.

## Features

- **Two schedulers**: constraint-based (CSP) and genetic algorithm
- **Three views**: whole timetable, per teacher, per student (with clash warnings)
- **PDF export** for each view, with custom colours
- **Data entry** by form, or bulk import from an Excel template
- **Institution settings**: hours, class length, breaks, lunch, rooms, departments, PDF output
- **Sample data** generator (small, large or custom)

## Quick start

```bash
git clone https://github.com/hasnainsaleem18/AI-Academic-Timetable-Scheduler-.git
cd AI-Academic-Timetable-Scheduler-
pip install -r requirements.txt
streamlit run app.py
```

Then open <http://localhost:8501>. The SQLite database (`timetable.db`) is created locally.

## Using the app

| Page | What you can do |
| --- | --- |
| Schedule Viewer | Browse general, teacher and student timetables, export PDFs, delete the timetable |
| Generate Schedule | Pick an algorithm and the number of rooms (1–20) |
| Data Management | Download the Excel template, import a file, add or delete records, update enrolments |
| Institution Settings | Configure the institution, then save or reset |
| Utilities | Generate sample data or delete all data |

> Importing an Excel file **replaces** the existing data.

Genetic algorithm controls: population size (10–200, default 50), mutation rate (0–0.5, default 0.1) and student conflict weight (1–10, default 3).

## How scheduling works

Each course gets one session in the day's time slots.

### Constraint scheduler (`scheduler.py`)

1. Ranks courses by `enrolment × 3 + teacher's course count × 2`.
2. Places each one in the earliest valid slot, trying rooms in random order.
3. Checks room, teacher and student clashes, lunch, working hours and the consecutive-class limit.
4. Retries unplaced courses in a second, relaxed pass.

It is greedy: it does not backtrack.

### Genetic algorithm (`genetic_scheduler.py`)

- **Starting population**: random, time-spread, teacher-grouped and student-aware schedules
- **Penalties**: 10 for a room, teacher or working-hours violation; a configurable weight for student clashes; smaller ones for lunch, workload and short breaks
- **Fitness**: `1 / (1 + 0.1 × penalty²)`
- **Evolution**: elitism, tournament selection, three crossover methods, adaptive mutation
- **Stopping**: up to 5 restarts of 1,000 generations each, ending early on a near-perfect result

## Configuration

Settings are read from the database first, then `institution_config.json`, then built-in defaults.

## Project structure

```
app.py                    Streamlit interface
scheduler.py              Constraint-based scheduler
genetic_scheduler.py      Genetic algorithm
models.py                 Dataclasses
database.py               SQLAlchemy tables
config.py                 Settings loading and saving
institution_settings.py   Settings page
excel_processor.py        Excel template, import and validation
pdf_generator.py          ReportLab PDF export
utils.py                  Time slot generation
simple_app.py             Streamlit smoke-test page
institution_config.json   Saved settings
general_schedule.pdf      Sample export
generated-icon.png        Icon
docx/                     Developer documentation
```

**Stack:** Python, Streamlit, SQLAlchemy, SQLite, pandas, ReportLab, XlsxWriter, openpyxl.

## Documentation

- [Full documentation](docx/Documentation.md)
- [Constraint scheduler guide](docx/ConstraintSatisfaction_DeveloperGuide.md)
- [Genetic algorithm guide](docx/GeneticAlgorithm_DeveloperGuide.md)
- [Tech stack](docx/TECH-STACK.md)

## Known limitations

- The genetic algorithm can return a timetable with **some courses missing** while reporting no conflicts. Check that every course appears, or use the constraint scheduler.
- The constraint scheduler reports courses it could not place only in the terminal.
- The timetable covers a single day; the working-days and weekend settings do not affect scheduling.
- On/off settings loaded from the database may stay on after being unticked.
