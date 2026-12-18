import os
import re
import secrets
from functools import wraps
from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from sqlalchemy.exc import IntegrityError
from models import db, Student, Instructor, Course, Enrollment

DEPARTMENTS = ('Computer Science', 'Mathematics', 'Business', 'English', 'Science', 'Other')
EMAIL_PATTERN = re.compile(r'^[^\s@]+@[^\s@]+\.[^\s@]+$')


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get('SECRET_KEY', 'local-class-project-change-me'),
        SQLALCHEMY_DATABASE_URI='sqlite:///database.db',
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )
    if test_config:
        app.config.update(test_config)
    db.init_app(app)

    with app.app_context():
        db.create_all()

    @app.context_processor
    def add_ui_helpers():
        if '_csrf' not in session:
            session['_csrf'] = secrets.token_hex(24)
        return {'csrf_token': session['_csrf']}

    @app.before_request
    def check_form_token():
        if request.method == 'POST':
            expected = session.get('_csrf')
            if not expected or not secrets.compare_digest(request.form.get('_csrf', ''), expected):
                abort(400, description='Invalid form token. Refresh the page and try again.')

    def message_error(text, endpoint, **args):
        flash(text, 'error')
        return redirect(url_for(endpoint, **args))

    @app.get('/')
    def home():
        stats = {
            'students': db.session.query(Student).count(),
            'courses': db.session.query(Course).count(),
            'instructors': db.session.query(Instructor).count(),
            'enrollments': db.session.query(Enrollment).count(),
        }
        courses = db.session.execute(db.select(Course).order_by(Course.id.desc()).limit(5)).scalars().all()
        return render_template('index.html', stats=stats, courses=courses)

    @app.get('/students')
    def students():
        items = db.session.execute(db.select(Student).order_by(Student.name)).scalars().all()
        return render_template('students.html', students=items)

    @app.route('/students/new', methods=['GET', 'POST'])
    @app.route('/students/<int:student_id>/edit', methods=['GET', 'POST'])
    def student_form(student_id=None):
        item = db.get_or_404(Student, student_id) if student_id is not None else None
        if request.method == 'POST':
            name = request.form.get('name', '').strip()
            email = request.form.get('email', '').strip().lower()
            if not name or len(name) > 100 or len(email) > 120 or not EMAIL_PATTERN.fullmatch(email):
                flash('Enter a valid name and email address.', 'error')
            else:
                obj = item or Student()
                obj.name, obj.email = name, email
                db.session.add(obj)
                try:
                    db.session.commit()
                    flash('Student saved successfully.', 'success')
                    return redirect(url_for('students'))
                except IntegrityError:
                    db.session.rollback()
                    flash('That student email address is already in use.', 'error')
        return render_template('form.html', kind='student', object=item, departments=DEPARTMENTS)

    @app.post('/students/<int:student_id>/delete')
    def student_delete(student_id):
        db.session.delete(db.get_or_404(Student, student_id))
        db.session.commit()
        flash('Student deleted.', 'success')
        return redirect(url_for('students'))

    @app.get('/instructors')
    def instructors():
        items = db.session.execute(db.select(Instructor).order_by(Instructor.name)).scalars().all()
        return render_template('instructors.html', instructors=items)

    @app.route('/instructors/new', methods=['GET', 'POST'])
    @app.route('/instructors/<int:instructor_id>/edit', methods=['GET', 'POST'])
    def instructor_form(instructor_id=None):
        item = db.get_or_404(Instructor, instructor_id) if instructor_id is not None else None
        if request.method == 'POST':
            name = request.form.get('name', '').strip()
            email = request.form.get('email', '').strip().lower()
            department = request.form.get('department', '')
            if not name or len(name) > 100 or len(email) > 120 or not EMAIL_PATTERN.fullmatch(email) or department not in DEPARTMENTS:
                flash('Enter a valid name, email, and department.', 'error')
            else:
                obj = item or Instructor()
                obj.name, obj.email, obj.department = name, email, department
                db.session.add(obj)
                try:
                    db.session.commit()
                    flash('Instructor saved successfully.', 'success')
                    return redirect(url_for('instructors'))
                except IntegrityError:
                    db.session.rollback()
                    flash('That instructor email address is already in use.', 'error')
        return render_template('form.html', kind='instructor', object=item, departments=DEPARTMENTS)

    @app.post('/instructors/<int:instructor_id>/delete')
    def instructor_delete(instructor_id):
        obj = db.get_or_404(Instructor, instructor_id)
        for course in obj.courses:
            course.instructor = None
        db.session.delete(obj)
        db.session.commit()
        flash('Instructor deleted; their courses remain unassigned.', 'success')
        return redirect(url_for('instructors'))

    @app.get('/courses')
    def courses():
        items = db.session.execute(db.select(Course).order_by(Course.title)).scalars().all()
        return render_template('courses.html', courses=items)

    @app.route('/courses/new', methods=['GET', 'POST'])
    @app.route('/courses/<int:course_id>/edit', methods=['GET', 'POST'])
    def course_form(course_id=None):
        item = db.get_or_404(Course, course_id) if course_id is not None else None
        choices = db.session.execute(db.select(Instructor).order_by(Instructor.name)).scalars().all()
        if request.method == 'POST':
            title = request.form.get('title', '').strip()
            description = request.form.get('description', '').strip()
            raw_id = request.form.get('instructor_id', '')
            instructor_id = None
            if raw_id:
                if not raw_id.isdigit() or db.session.get(Instructor, int(raw_id)) is None:
                    return message_error('Select a valid instructor.', 'course_form', **({'course_id': course_id} if course_id else {}))
                instructor_id = int(raw_id)
            if not title or len(title) > 100 or len(description) > 3000:
                flash('Provide a course title (100 characters max) and description (3000 max).', 'error')
            else:
                obj = item or Course()
                obj.title, obj.description, obj.instructor_id = title, description, instructor_id
                db.session.add(obj)
                db.session.commit()
                flash('Course saved successfully.', 'success')
                return redirect(url_for('courses'))
        return render_template('form.html', kind='course', object=item, instructors=choices)

    @app.post('/courses/<int:course_id>/delete')
    def course_delete(course_id):
        db.session.delete(db.get_or_404(Course, course_id))
        db.session.commit()
        flash('Course deleted.', 'success')
        return redirect(url_for('courses'))

    @app.get('/enrollments')
    def enrollments():
        items = db.session.execute(db.select(Enrollment).order_by(Enrollment.id.desc())).scalars().all()
        students = db.session.execute(db.select(Student).order_by(Student.name)).scalars().all()
        courses = db.session.execute(db.select(Course).order_by(Course.title)).scalars().all()
        return render_template('enrollments.html', enrollments=items, students=students, courses=courses)

    @app.post('/enrollments/new')
    def enrollment_create():
        sid, cid = request.form.get('student_id', ''), request.form.get('course_id', '')
        if not sid.isdigit() or not cid.isdigit() or not db.session.get(Student, int(sid)) or not db.session.get(Course, int(cid)):
            return message_error('Select a valid student and course.', 'enrollments')
        db.session.add(Enrollment(student_id=int(sid), course_id=int(cid)))
        try:
            db.session.commit()
            flash('Student enrolled successfully.', 'success')
        except IntegrityError:
            db.session.rollback()
            flash('This student is already enrolled in that course.', 'error')
        return redirect(url_for('enrollments'))

    @app.post('/enrollments/<int:enrollment_id>/delete')
    def enrollment_delete(enrollment_id):
        db.session.delete(db.get_or_404(Enrollment, enrollment_id))
        db.session.commit()
        flash('Enrollment removed.', 'success')
        return redirect(url_for('enrollments'))

    return app

app = create_app()

if __name__ == '__main__':
    app.run(debug=True)
