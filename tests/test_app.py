import pytest
from app import create_app
from models import db, Student, Instructor, Course, Enrollment

@pytest.fixture
def client(tmp_path):
    app = create_app({'TESTING': True, 'SECRET_KEY': 'test-secret', 'SQLALCHEMY_DATABASE_URI': f'sqlite:///{tmp_path / "test.db"}'})
    with app.test_client() as client:
        yield client, app

def submit(client, path, data):
    client.get('/')
    with client.session_transaction() as sess:
        token = sess['_csrf']
    return client.post(path, data={**data, '_csrf': token}, follow_redirects=True)

def test_all_pages_and_crud(client):
    c, app = client
    for url in ['/', '/students', '/instructors', '/courses', '/enrollments', '/students/new', '/instructors/new', '/courses/new']:
        assert c.get(url).status_code == 200, url
    assert b'Student saved' in submit(c, '/students/new', {'name':'Alex Doe', 'email':'Alex@example.com'}).data
    assert b'Instructor saved' in submit(c, '/instructors/new', {'name':'Prof Lane', 'email':'lane@example.com', 'department':'Computer Science'}).data
    assert b'Course saved' in submit(c, '/courses/new', {'title':'Python 101','description':'Basics','instructor_id':'1'}).data
    assert b'enrolled successfully' in submit(c, '/enrollments/new', {'student_id':'1','course_id':'1'}).data
    assert b'already enrolled' in submit(c, '/enrollments/new', {'student_id':'1','course_id':'1'}).data
    assert b'already in use' in submit(c, '/students/new', {'name':'Duplicate','email':'alex@example.com'}).data
    assert b'Student saved' in submit(c, '/students/1/edit', {'name':'Alex Updated','email':'alex@example.com'}).data
    assert b'Course saved' in submit(c, '/courses/1/edit', {'title':'Python 102','description':'More basics','instructor_id':'1'}).data
    assert b'Instructor saved' in submit(c, '/instructors/1/edit', {'name':'Prof Lane Updated','email':'lane@example.com','department':'Science'}).data
    with app.app_context():
        assert db.session.query(Enrollment).count() == 1
        assert db.session.get(Course,1).instructor.name == 'Prof Lane Updated'
    assert b'Instructor deleted' in submit(c, '/instructors/1/delete', {}).data
    with app.app_context():
        assert db.session.get(Course,1).instructor_id is None
    assert b'Enrollment removed' in submit(c, '/enrollments/1/delete', {}).data
    assert b'Course deleted' in submit(c, '/courses/1/delete', {}).data
    assert b'Student deleted' in submit(c, '/students/1/delete', {}).data
    with app.app_context():
        assert db.session.query(Student).count() == 0
        assert db.session.query(Instructor).count() == 0
        assert db.session.query(Course).count() == 0
        assert db.session.query(Enrollment).count() == 0

def test_validation_and_csrf(client):
    c, app = client
    assert c.post('/students/new', data={'name':'A','email':'a@example.com'}).status_code == 400
    assert b'valid name and email' in submit(c, '/students/new', {'name':'','email':'bad'}).data
    assert b'valid instructor' in submit(c, '/courses/new', {'title':'Test','description':'', 'instructor_id':'999'}).data
    assert b'valid student and course' in submit(c, '/enrollments/new', {'student_id':'55','course_id':'99'}).data

def test_cascade_deletes(client):
    c, app = client
    submit(c, '/students/new', {'name':'Student','email':'student@example.com'})
    submit(c, '/courses/new', {'title':'Course','description':'A class','instructor_id':''})
    submit(c, '/enrollments/new', {'student_id':'1','course_id':'1'})
    submit(c, '/students/1/delete', {})
    with app.app_context():
        assert db.session.query(Enrollment).count() == 0
