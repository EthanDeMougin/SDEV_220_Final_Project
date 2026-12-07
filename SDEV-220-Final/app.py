from flask import Flask, render_template
from models import *

app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
db.innit_app(app)

@app.route("/")
def home():
    stats = {
        "students": 20,
        "courses": 5,
        "instructors": 3
    }
    return render_template("index.html", stats=stats)

@app.route("/students")
def students():
    return render_template("students.html")

@app.route("/courses")
def courses():
    return render_template("courses.html")

@app.route("/instructors")
def instructors():
    return render_template("instructors.html")

if __name__ == "__main__":
    app.run(debug=True)