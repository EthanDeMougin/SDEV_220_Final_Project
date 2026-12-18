# CampusFlow | Student Course Management System

A local classroom LMS administration demo built from the original `app.py`, `models.py`, `index.html`, and `layout.html` structure.

## Setup

Requires Python 3.10+.

1. Open a terminal in this folder (`lms_project`).
2. Create a virtual environment: `python -m venv .venv`
3. Activate it:
   - Windows PowerShell: `.venv\Scripts\Activate.ps1`
   - macOS/Linux: `source .venv/bin/activate`
4. Install dependencies: `python -m pip install -r requirements.txt`
5. Run: `python app.py`
6. Visit `http://127.0.0.1:5000` in your browser.

The SQLite database is created at `instance/database.db` on first launch. No sample records are inserted. Add a student and instructor, create a course, then enroll the student to see dashboard counts change.

## Tests

Run `python -m pytest -q`. Tests use an isolated temporary SQLite database and do not modify your demo database.

## Features

- Students: create, list, edit, delete, validate emails
- Instructors: create, list, edit, delete, assign departments
- Courses: create, list, edit, delete, associate an instructor
- Enrollments: enroll a student in a course, prevent duplicates, remove an enrollment
- Dashboard with live totals, recent courses and enrollment counts
- Responsive HTML/CSS with input validation and feedback messages

## Class relationships

- `Student` 1-to-many `Enrollment`
- `Course` 1-to-many `Enrollment`
- `Instructor` 1-to-many `Course`
- `Enrollment` joins Student and Course, permitting many-to-many enrollment.

## Collections demonstrated

- `stats` dictionary in `home()` maps dashboard metric names to counts.
- Query results returned as lists for table rendering.
- `DEPARTMENTS` immutable tuple contains department choices.
- Course/enrollment query results can be used as arrays of records (Python lists).

## Scope / limitations

This is a **local instructional demo**, not a public production LMS. There is no account login, permissions, password management, assignment submissions, backups, or gradebook. Do not store real student information. The Flask development server and default secret key are not suitable for deployment. If publishing, implement proper authorization, deployment configuration, secret management, backups, and security reviews.

Changing `models.py` after tables are created does **not** migrate schema automatically. For brand-new demo data only, stop the app and remove `instance/database.db` to recreate it (this permanently deletes demo records); otherwise implement schema migrations.
