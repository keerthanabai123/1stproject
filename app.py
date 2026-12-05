
import os
import uuid
from datetime import datetime

import pymysql
from pymysql.cursors import DictCursor
from flask import (
    Flask, request, redirect, url_for,
    session, flash, render_template_string
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from markupsafe import Markup


# ============================================================
# 1. APPLICATION CONFIGURATION
# ============================================================

app = Flask(__name__)

app.secret_key = "foodcare_change_this_secret_key_before_deployment"

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

UPLOAD_FOLDER = os.path.join("static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

# Enter your MySQL password privately here.
DB_HOST = "localhost"
DB_USER = "root"
DB_PASSWORD = "FoodCare@2026New"
DB_NAME = "foodcare_db"
# Demo administrator account.
# Change this password before using the application.
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "Admin@123"


# ============================================================
# 2. DATABASE CONNECTION
# ============================================================

def get_db_connection(database=True):
    config = {
        "host": DB_HOST,
        "user": DB_USER,
        "password": DB_PASSWORD,
        "cursorclass": DictCursor,
        "autocommit": False
    }

    if database:
        config["database"] = DB_NAME

    return pymysql.connect(**config)


def initialize_database():
    # Create database automatically.
    connection = get_db_connection(database=False)

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        connection.commit()
    finally:
        connection.close()

    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS students (
                    student_id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    email VARCHAR(150) NOT NULL UNIQUE,
                    password VARCHAR(255) NOT NULL,
                    department VARCHAR(100),
                    hostel_name VARCHAR(100),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS admins (
                    admin_id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(100) NOT NULL UNIQUE,
                    password VARCHAR(255) NOT NULL
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS complaints (
                    complaint_id INT AUTO_INCREMENT PRIMARY KEY,
                    student_id INT NOT NULL,
                    location_type VARCHAR(30) NOT NULL,
                    location_name VARCHAR(150),
                    meal_type VARCHAR(30) NOT NULL,
                    category VARCHAR(50) NOT NULL,
                    description TEXT NOT NULL,
                    image VARCHAR(255),
                    status VARCHAR(30) DEFAULT 'Submitted',
                    admin_remarks TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (student_id)
                        REFERENCES students(student_id)
                        ON DELETE CASCADE
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS feedback (
                    feedback_id INT AUTO_INCREMENT PRIMARY KEY,
                    student_id INT NOT NULL,
                    location_type VARCHAR(30) NOT NULL,
                    rating INT NOT NULL,
                    comments TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (student_id)
                        REFERENCES students(student_id)
                        ON DELETE CASCADE
                )
            """)

            # Create the demo administrator if it doesn't exist.
            cursor.execute(
                "SELECT admin_id FROM admins WHERE username = %s",
                (ADMIN_USERNAME,)
            )

            if not cursor.fetchone():
                cursor.execute(
                    "INSERT INTO admins (username, password) VALUES (%s, %s)",
                    (
                        ADMIN_USERNAME,
                        generate_password_hash(ADMIN_PASSWORD)
                    )
                )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ============================================================
# 3. COMMON HELPERS
# ============================================================

def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def student_required():
    return session.get("student_id") is not None


def admin_required():
    return session.get("admin_id") is not None


BASE_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{{ title }} | FoodCare</title>

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css"
          rel="stylesheet">

    <style>
        body {
            background: #f4f8f5;
            font-family: Arial, sans-serif;
        }

        .navbar {
            background: #176b45;
        }

        .navbar-brand {
            font-weight: bold;
            font-size: 24px;
        }

        .hero {
            background: linear-gradient(120deg, #176b45, #3ca66b);
            color: white;
            padding: 55px 25px;
            border-radius: 15px;
        }

        .main-card {
            border: none;
            border-radius: 14px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.07);
        }

        .btn-food {
            background: #176b45;
            color: white;
        }

        .btn-food:hover {
            background: #105236;
            color: white;
        }

        .section-title {
            color: #176b45;
            font-weight: bold;
        }

        footer {
            margin-top: 50px;
            background: #176b45;
            color: white;
            padding: 18px;
            text-align: center;
        }
    </style>
</head>

<body>

<nav class="navbar navbar-expand-lg navbar-dark">
    <div class="container">
        <a class="navbar-brand" href="/">🍃 FoodCare</a>

        <button class="navbar-toggler" type="button"
                data-bs-toggle="collapse" data-bs-target="#navMenu">
            <span class="navbar-toggler-icon"></span>
        </button>

        <div class="collapse navbar-collapse" id="navMenu">
            <ul class="navbar-nav ms-auto">

                <li class="nav-item">
                    <a class="nav-link" href="/">Home</a>
                </li>

                {% if session.get('student_id') %}
                    <li class="nav-item">
                        <a class="nav-link" href="/student/dashboard">
                            Dashboard
                        </a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" href="/complaint/new">
                            Submit Complaint
                        </a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" href="/feedback">
                            Feedback
                        </a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" href="/logout">Logout</a>
                    </li>

                {% elif session.get('admin_id') %}
                    <li class="nav-item">
                        <a class="nav-link" href="/admin/dashboard">
                            Admin Dashboard
                        </a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" href="/logout">Logout</a>
                    </li>

                {% else %}
                    <li class="nav-item">
                        <a class="nav-link" href="/register">Register</a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" href="/login">Student Login</a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" href="/admin/login">Admin Login</a>
                    </li>
                {% endif %}

            </ul>
        </div>
    </div>
</nav>

<div class="container mt-4">

    {% with messages = get_flashed_messages(with_categories=true) %}
        {% for category, message in messages %}
            <div class="alert alert-{{ category }} alert-dismissible fade show">
                {{ message }}
                <button type="button" class="btn-close"
                        data-bs-dismiss="alert"></button>
            </div>
        {% endfor %}
    {% endwith %}

    {{ content }}

</div>

<footer>
    <p class="mb-0">
        © 2026 FoodCare | Smart Food Complaint Management Portal
    </p>
</footer>

<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js">
</script>

</body>
</html>
"""


def show_page(title, template, **context):
    page_content = render_template_string(template, **context)

    return render_template_string(
        BASE_TEMPLATE,
        title=title,
        content=Markup(page_content)
    )


# ============================================================
# 4. HOME PAGE
# ============================================================

@app.route("/")
def home():
    return show_page("Home", """
    <div class="hero text-center">
        <h1 class="display-5 fw-bold">Welcome to FoodCare 🍃</h1>
        <p class="lead mt-3">
            Your voice matters. Help us improve food quality,
            hygiene and service.
        </p>

        {% if not session.get('student_id') and not session.get('admin_id') %}
            <a href="/register" class="btn btn-light btn-lg mt-3">
                Get Started
            </a>
        {% elif session.get('student_id') %}
            <a href="/student/dashboard" class="btn btn-light btn-lg mt-3">
                My Dashboard
            </a>
        {% else %}
            <a href="/admin/dashboard" class="btn btn-light btn-lg mt-3">
                Admin Dashboard
            </a>
        {% endif %}
    </div>

    <
<div class="row mt-5 g-4">

    <div class="col-md-4">
        <a href="/complaint/new" class="text-decoration-none text-dark">
            <div class="card main-card p-4 text-center h-100">
                <h2>🍽️</h2>
                <h4>Food Complaints</h4>
                <p>Report food quality and service problems easily.</p>
            </div>
        </a>
    </div>

    <div class="col-md-4">
        <a href="/student/dashboard" class="text-decoration-none text-dark">
            <div class="card main-card p-4 text-center h-100">
                <h2>📋</h2>
                <h4>Track Complaints</h4>
                <p>Check the progress of your submitted complaints.</p>
            </div>
        </a>
    </div>
    

    <div class="col-md-4">
        <a href="/feedback" class="text-decoration-none text-dark">
            <div class="card main-card p-4 text-center h-100">
                <h2>⭐</h2>
                <h4>Give Feedback</h4>
                <p>Rate food and share suggestions for improvement.</p>
            </div>
        </a>
    </div>

</div>

        <h3 class="section-title">One Platform. Better Food.</h3>
        <p>Designed for hostel mess and college canteen services.</p>
    </div>
    """)


# ============================================================
# 5. STUDENT REGISTRATION
# ============================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        department = request.form.get("department", "").strip()
        hostel_name = request.form.get("hostel_name", "").strip()

        if not name or not email or not password:
            flash("Please fill all required fields.", "warning")
            return redirect(url_for("register"))

        if len(password) < 6:
            flash("Password must contain at least 6 characters.", "warning")
            return redirect(url_for("register"))

        connection = get_db_connection()

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO students
                    (name, email, password, department, hostel_name)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        name,
                        email,
                        generate_password_hash(password),
                        department,
                        hostel_name
                    )
                )

            connection.commit()
            flash("Registration successful! Please log in.", "success")
            return redirect(url_for("login"))

        except pymysql.err.IntegrityError:
            connection.rollback()
            flash("This email is already registered.", "danger")

        except Exception as error:
            connection.rollback()
            print("Registration error:", error)
            flash("Registration failed. Please try again.", "danger")

        finally:
            connection.close()

    return show_page("Student Registration", """
    <div class="row justify-content-center">
        <div class="col-md-7 col-lg-6">
            <div class="card main-card p-4">
                <h2 class="section-title text-center mb-4">
                    Student Registration
                </h2>

                <form method="POST">

                    <label class="form-label">Full Name *</label>
                    <input type="text" name="name" class="form-control mb-3"
                           required>

                    <label class="form-label">Email Address *</label>
                    <input type="email" name="email" class="form-control mb-3"
                           required>

                    <label class="form-label">Password *</label>
                    <input type="password" name="password"
                           class="form-control mb-3" minlength="6" required>

                    <label class="form-label">Department</label>
                    <input type="text" name="department"
                           class="form-control mb-3">

                    <label class="form-label">Hostel Name (if applicable)</label>
                    <input type="text" name="hostel_name"
                           class="form-control mb-3">

                    <button class="btn btn-food w-100">
                        Register
                    </button>
                </form>

                <p class="text-center mt-3">
                    Already registered? <a href="/login">Login here</a>
                </p>
            </div>
        </div>
    </div>
    """)


# ============================================================
# 6. STUDENT LOGIN
# ============================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = get_db_connection()

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT * FROM students WHERE email = %s",
                    (email,)
                )
                student = cursor.fetchone()

            if student and check_password_hash(
                student["password"], password
            ):
                session.clear()
                session["student_id"] = student["student_id"]
                session["student_name"] = student["name"]

                flash("Welcome to FoodCare!", "success")
                return redirect(url_for("student_dashboard"))

            flash("Invalid email or password.", "danger")

        finally:
            connection.close()

    return show_page("Student Login", """
    <div class="row justify-content-center">
        <div class="col-md-5">
            <div class="card main-card p-4">
                <h2 class="section-title text-center mb-4">
                    Student Login
                </h2>

                <form method="POST">
                    <label class="form-label">Email</label>
                    <input type="email" name="email"
                           class="form-control mb-3" required>

                    <label class="form-label">Password</label>
                    <input type="password" name="password"
                           class="form-control mb-3" required>

                    <button class="btn btn-food w-100">Login</button>
                </form>

                <p class="text-center mt-3">
                    New student? <a href="/register">Register here</a>
                </p>
            </div>
        </div>
    </div>
    """)


# ============================================================
# 7. STUDENT DASHBOARD
# ============================================================

@app.route("/student/dashboard")
def student_dashboard():

    if not student_required():
        return redirect(url_for("login"))

    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT * FROM complaints
                WHERE student_id = %s
                ORDER BY created_at DESC
                """,
                (session["student_id"],)
            )
            complaints = cursor.fetchall()

    finally:
        connection.close()

    return show_page(
        "Student Dashboard",
        """
        <h2 class="section-title">
            Welcome, {{ session.get('student_name') }}!
        </h2>

        <p>Manage your food complaints and feedback here.</p>

        <div class="row g-3 my-3">

            <div class="col-md-6">
                <a href="/complaint/new"
                   class="btn btn-food btn-lg w-100">
                    + Submit New Complaint
                </a>
            </div>

            <div class="col-md-6">
                <a href="/feedback"
                   class="btn btn-outline-success btn-lg w-100">
                    ⭐ Give Food Feedback
                </a>
            </div>

        </div>

        <div class="card main-card p-3 mt-4">
            <h4 class="section-title">My Complaints</h4>

            {% if complaints %}
            <div class="table-responsive">
                <table class="table table-hover align-middle">
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Location</th>
                            <th>Category</th>
                            <th>Meal</th>
                            <th>Status</th>
                            <th>Date</th>
                        </tr>
                    </thead>

                    <tbody>
                    {% for c in complaints %}
                        <tr>
                            <td>#{{ c.complaint_id }}</td>
                            <td>
                                {{ c.location_type }}<br>
                                <small>{{ c.location_name or '' }}</small>
                            </td>
                            <td>{{ c.category }}</td>
                            <td>{{ c.meal_type }}</td>
                            <td>
                                {% if c.status == 'Resolved' %}
                                    <span class="badge bg-success">
                                        Resolved
                                    </span>
                                {% elif c.status == 'Rejected' %}
                                    <span class="badge bg-danger">
                                        Rejected
                                    </span>
                                {% elif c.status == 'In Progress' %}
                                    <span class="badge bg-primary">
                                        In Progress
                                    </span>
                                {% else %}
                                    <span class="badge bg-warning text-dark">
                                        Submitted
                                    </span>
                                {% endif %}
                            </td>
                            <td>{{ c.created_at.strftime('%d-%m-%Y') }}</td>
                        </tr>

                        {% if c.admin_remarks %}
                        <tr>
                            <td colspan="6">
                                <strong>Admin remarks:</strong>
                                {{ c.admin_remarks }}
                            </td>
                        </tr>
                        {% endif %}
                    {% endfor %}
                    </tbody>
                </table>
            </div>

            {% else %}
                <p class="text-muted">
                    You haven't submitted any complaints yet.
                </p>
            {% endif %}
        </div>
        """,
        complaints=complaints
    )


# ============================================================
# 8. SUBMIT FOOD COMPLAINT
# ============================================================

@app.route("/complaint/new", methods=["GET", "POST"])
def new_complaint():

    if not student_required():
        return redirect(url_for("login"))

    if request.method == "POST":

        location_type = request.form.get("location_type", "")
        location_name = request.form.get("location_name", "").strip()
        meal_type = request.form.get("meal_type", "")
        category = request.form.get("category", "")
        description = request.form.get("description", "").strip()

        valid_locations = {"Hostel Mess", "College Canteen"}
        valid_meals = {"Breakfast", "Lunch", "Dinner", "Snacks"}
        valid_categories = {
            "Food Quality", "Hygiene", "Taste",
            "Quantity", "Other"
        }

        if (
            location_type not in valid_locations
            or meal_type not in valid_meals
            or category not in valid_categories
            or not description
        ):
            flash("Please provide valid complaint details.", "warning")
            return redirect(url_for("new_complaint"))

        image_name = None
        image_file = request.files.get("image")

        if image_file and image_file.filename:

            if not allowed_file(image_file.filename):
                flash("Only PNG, JPG, JPEG and WEBP images are allowed.",
                      "danger")
                return redirect(url_for("new_complaint"))

            extension = image_file.filename.rsplit(".", 1)[1].lower()
            image_name = str(uuid.uuid4()) + "." + extension

            image_file.save(
                os.path.join(UPLOAD_FOLDER, image_name)
            )

        connection = get_db_connection()

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO complaints
                    (
                        student_id, location_type, location_name,
                        meal_type, category, description, image
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        session["student_id"],
                        location_type,
                        location_name,
                        meal_type,
                        category,
                        description,
                        image_name
                    )
                )

            connection.commit()
            flash("Your complaint has been submitted successfully!",
                  "success")
            return redirect(url_for("student_dashboard"))

        except Exception as error:
            connection.rollback()
            print("Complaint error:", error)
            flash("Unable to submit complaint.", "danger")

        finally:
            connection.close()

    return show_page("Submit Complaint", """
    <div class="row justify-content-center">
        <div class="col-md-8">
            <div class="card main-card p-4">

                <h2 class="section-title text-center mb-4">
                    Submit Food Complaint
                </h2>

                <form method="POST" enctype="multipart/form-data">

                    <label class="form-label">
                        Complaint Location *
                    </label>

                    <select name="location_type"
                            class="form-select mb-3" required>
                        <option value="">Select location</option>
                        <option>Hostel Mess</option>
                        <option>College Canteen</option>
                    </select>

                    <label class="form-label">
                        Mess / Canteen Name
                    </label>
                    <input type="text" name="location_name"
                           class="form-control mb-3"
                           placeholder="Enter location name">

                    <label class="form-label">Meal Type *</label>
                    <select name="meal_type"
                            class="form-select mb-3" required>
                        <option value="">Select meal</option>
                        <option>Breakfast</option>
                        <option>Lunch</option>
                        <option>Dinner</option>
                        <option>Snacks</option>
                    </select>

                    <label class="form-label">Complaint Category *</label>
                    <select name="category"
                            class="form-select mb-3" required>
                        <option value="">Select category</option>
                        <option>Food Quality</option>
                        <option>Hygiene</option>
                        <option>Taste</option>
                        <option>Quantity</option>
                        <option>Other</option>
                    </select>

                    <label class="form-label">
                        Complaint Description *
                    </label>
                    <textarea name="description"
                              class="form-control mb-3"
                              rows="4" required
                              placeholder="Describe your complaint..."></textarea>

                    <label class="form-label">
                        Upload Food Image (Optional)
                    </label>
                    <input type="file" name="image"
                           class="form-control mb-3"
                           accept=".png,.jpg,.jpeg,.webp">

                    <button class="btn btn-food w-100">
                        Submit Complaint
                    </button>

                </form>
            </div>
        </div>
    </div>
    """)


# ============================================================
# 9. STUDENT FEEDBACK
# ============================================================

@app.route("/feedback", methods=["GET", "POST"])
def feedback():

    if not student_required():
        return redirect(url_for("login"))

    if request.method == "POST":

        location_type = request.form.get("location_type", "")
        rating = request.form.get("rating", "")
        comments = request.form.get("comments", "").strip()

        if location_type not in {"Hostel Mess", "College Canteen"}:
            flash("Please select a valid location.", "warning")
            return redirect(url_for("feedback"))

        try:
            rating = int(rating)
            if rating < 1 or rating > 5:
                raise ValueError()
        except (ValueError, TypeError):
            flash("Please select a rating between 1 and 5.", "warning")
            return redirect(url_for("feedback"))

        connection = get_db_connection()

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO feedback
                    (student_id, location_type, rating, comments)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        session["student_id"],
                        location_type,
                        rating,
                        comments
                    )
                )

            connection.commit()
            flash("Thank you for your feedback!", "success")
            return redirect(url_for("student_dashboard"))

        except Exception as error:
            connection.rollback()
            print("Feedback error:", error)
            flash("Unable to submit feedback.", "danger")

        finally:
            connection.close()

    return show_page("Food Feedback", """
    <div class="row justify-content-center">
        <div class="col-md-7">
            <div class="card main-card p-4">

                <h2 class="section-title text-center">
                    Food Feedback ⭐
                </h2>

                <p class="text-center text-muted">
                    Help us improve the food experience.
                </p>

                <form method="POST">

                    <label class="form-label">
                        Select Location
                    </label>
                    <select name="location_type"
                            class="form-select mb-3" required>
                        <option value="">Select location</option>
                        <option>Hostel Mess</option>
                        <option>College Canteen</option>
                    </select>

                    <label class="form-label">Rating</label>
                    <select name="rating"
                            class="form-select mb-3" required>
                        <option value="">Select rating</option>
                        <option value="5">5 - Excellent</option>
                        <option value="4">4 - Very Good</option>
                        <option value="3">3 - Good</option>
                        <option value="2">2 - Average</option>
                        <option value="1">1 - Poor</option>
                    </select>

                    <label class="form-label">Comments</label>
                    <textarea name="comments"
                              class="form-control mb-3"
                              rows="4"
                              placeholder="Share your suggestions..."></textarea>

                    <button class="btn btn-food w-100">
                        Submit Feedback
                    </button>

                </form>
            </div>
        </div>
    </div>
    """)


# ============================================================
# 10. ADMIN LOGIN
# ============================================================

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        connection = get_db_connection()

        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT * FROM admins WHERE username = %s",
                    (username,)
                )
                admin = cursor.fetchone()

            if admin and check_password_hash(
                admin["password"], password
            ):
                session.clear()
                session["admin_id"] = admin["admin_id"]
                session["admin_username"] = admin["username"]

                flash("Admin login successful.", "success")
                return redirect(url_for("admin_dashboard"))

            flash("Invalid administrator credentials.", "danger")

        finally:
            connection.close()

    return show_page("Admin Login", """
    <div class="row justify-content-center">
        <div class="col-md-5">
            <div class="card main-card p-4">

                <h2 class="section-title text-center mb-4">
                    Administrator Login
                </h2>

                <form method="POST">

                    <label class="form-label">Username</label>
                    <input type="text" name="username"
                           class="form-control mb-3" required>

                    <label class="form-label">Password</label>
                    <input type="password" name="password"
                           class="form-control mb-3" required>

                    <button class="btn btn-food w-100">
                        Admin Login
                    </button>

                </form>
            </div>
        </div>
    </div>
    """)


# ============================================================
# 11. ADMIN DASHBOARD
# ============================================================

@app.route("/admin/dashboard")
def admin_dashboard():

    if not admin_required():
        return redirect(url_for("admin_login"))

    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT c.*, s.name AS student_name,
                       s.email AS student_email
                FROM complaints c
                JOIN students s ON c.student_id = s.student_id
                ORDER BY c.created_at DESC
            """)
            complaints = cursor.fetchall()

            cursor.execute(
                "SELECT COUNT(*) AS total FROM complaints"
            )
            total = cursor.fetchone()["total"]

            cursor.execute("""
                SELECT COUNT(*) AS total
                FROM complaints WHERE status = 'Submitted'
            """)
            submitted = cursor.fetchone()["total"]

            cursor.execute("""
                SELECT COUNT(*) AS total
                FROM complaints WHERE status = 'In Progress'
            """)
            in_progress = cursor.fetchone()["total"]

            cursor.execute("""
                SELECT COUNT(*) AS total
                FROM complaints WHERE status = 'Resolved'
            """)
            resolved = cursor.fetchone()["total"]

            cursor.execute("""
                SELECT f.*, s.name AS student_name
                FROM feedback f
                JOIN students s ON f.student_id = s.student_id
                ORDER BY f.created_at DESC
            """)
            feedback_list = cursor.fetchall()

    finally:
        connection.close()

    return show_page(
        "Admin Dashboard",
        """
        <h2 class="section-title">
            Administrator Dashboard
        </h2>

        <p>Welcome, {{ session.get('admin_username') }}!</p>

        <div class="row g-3 my-3">

            <div class="col-md-3">
                <div class="card main-card p-3 text-center">
                    <h3>{{ total }}</h3>
                    <p>Total Complaints</p>
                </div>
            </div>

            <div class="col-md-3">
                <div class="card main-card p-3 text-center">
                    <h3>{{ submitted }}</h3>
                    <p>Submitted</p>
                </div>
            </div>

            <div class="col-md-3">
                <div class="card main-card p-3 text-center">
                    <h3>{{ in_progress }}</h3>
                    <p>In Progress</p>
                </div>
            </div>

            <div class="col-md-3">
                <div class="card main-card p-3 text-center">
                    <h3>{{ resolved }}</h3>
                    <p>Resolved</p>
                </div>
            </div>

        </div>

        <div class="card main-card p-3 mt-4">
            <h4 class="section-title">Manage Complaints</h4>

            {% if complaints %}
            <div class="table-responsive">
                <table class="table table-bordered align-middle">

                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Student</th>
                            <th>Location</th>
                            <th>Complaint</th>
                            <th>Image</th>
                            <th>Status / Update</th>
                        </tr>
                    </thead>

                    <tbody>
                    {% for c in complaints %}
                        <tr>
                            <td>#{{ c.complaint_id }}</td>

                            <td>
                                {{ c.student_name }}<br>
                                <small>{{ c.student_email }}</small>
                            </td>

                            <td>
                                {{ c.location_type }}<br>
                                <small>{{ c.location_name or '' }}</small>
                            </td>

                            <td>
                                <strong>{{ c.category }}</strong><br>
                                {{ c.meal_type }}<br>
                                {{ c.description }}
                            </td>

                            <td>
                                {% if c.image %}
                                    <a href="{{ url_for('static', filename='uploads/' + c.image) }}"
                                       target="_blank">
                                        View Image
                                    </a>
                                {% else %}
                                    No image
                                {% endif %}
                            </td>

                            <td>
                                <form method="POST"
                                      action="/admin/update/{{ c.complaint_id }}">

                                    <select name="status"
                                            class="form-select mb-2" required>
                                        <option value="Submitted"
                                            {% if c.status == 'Submitted' %}selected{% endif %}>
                                            Submitted
                                        </option>

                                        <option value="In Progress"
                                            {% if c.status == 'In Progress' %}selected{% endif %}>
                                            In Progress
                                        </option>

                                        <option value="Resolved"
                                            {% if c.status == 'Resolved' %}selected{% endif %}>
                                            Resolved
                                        </option>

                                        <option value="Rejected"
                                            {% if c.status == 'Rejected' %}selected{% endif %}>
                                            Rejected
                                        </option>
                                    </select>

                                    <textarea name="admin_remarks"
                                              class="form-control mb-2"
                                              rows="2"
                                              placeholder="Admin remarks">{{ c.admin_remarks or '' }}</textarea>

                                    <button class="btn btn-food btn-sm w-100">
                                        Update
                                    </button>
                                </form>
                            </td>
                        </tr>
                    {% endfor %}
                    </tbody>

                </table>
            </div>

            {% else %}
                <p>No complaints have been submitted yet.</p>
            {% endif %}
        </div>

        <div class="card main-card p-3 mt-4">
            <h4 class="section-title">Student Feedback</h4>

            {% if feedback_list %}
                <div class="table-responsive">
                    <table class="table table-striped">
                        <thead>
                            <tr>
                                <th>Student</th>
                                <th>Location</th>
                                <th>Rating</th>
                                <th>Comments</th>
                                <th>Date</th>
                            </tr>
                        </thead>

                        <tbody>
                        {% for f in feedback_list %}
                            <tr>
                                <td>{{ f.student_name }}</td>
                                <td>{{ f.location_type }}</td>
                                <td>{{ f.rating }} / 5</td>
                                <td>{{ f.comments or '-' }}</td>
                                <td>{{ f.created_at.strftime('%d-%m-%Y') }}</td>
                            </tr>
                        {% endfor %}
                        </tbody>
                    </table>
                </div>
            {% else %}
                <p>No feedback received yet.</p>
            {% endif %}
        </div>
        """,
        complaints=complaints,
        feedback_list=feedback_list,
        total=total,
        submitted=submitted,
        in_progress=in_progress,
        resolved=resolved
    )


# ============================================================
# 12. ADMIN UPDATE COMPLAINT STATUS
# ============================================================

@app.route("/admin/update/<int:complaint_id>", methods=["POST"])
def update_complaint(complaint_id):

    if not admin_required():
        return redirect(url_for("admin_login"))

    status = request.form.get("status", "")
    remarks = request.form.get("admin_remarks", "").strip()

    valid_statuses = {
        "Submitted", "In Progress", "Resolved", "Rejected"
    }

    if status not in valid_statuses:
        flash("Invalid complaint status.", "danger")
        return redirect(url_for("admin_dashboard"))

    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE complaints
                SET status = %s, admin_remarks = %s
                WHERE complaint_id = %s
                """,
                (status, remarks, complaint_id)
            )

            if cursor.rowcount == 0:
                flash("Complaint not found.", "warning")
            else:
                flash("Complaint updated successfully.", "success")

        connection.commit()

    except Exception as error:
        connection.rollback()
        print("Update error:", error)
        flash("Unable to update complaint.", "danger")

    finally:
        connection.close()

    return redirect(url_for("admin_dashboard"))


# ============================================================
# 13. LOGOUT
# ============================================================

@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out successfully.", "success")
    return redirect(url_for("home"))


# ============================================================
# 14. RUN APPLICATION
# ============================================================

if __name__ == "__main__":

    try:
        initialize_database()
        print("FoodCare database initialized successfully!")
        print("Starting FoodCare application...")

        app.run(
            host="127.0.0.1",
            port=5000,
            debug=True
        )

    except Exception as error:
        print("\nERROR: FoodCare could not start.")
        print("Details:", error)
        print("\nCheck your MySQL server and database configuration.")

