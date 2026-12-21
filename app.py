
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import smtplib
import secrets
import hashlib
from datetime import datetime, timedelta
from email.message import EmailMessage
from flask_wtf.csrf import CSRFProtect
import time
from code_runner import run_python_code
import random
import os
from dotenv import load_dotenv

from flask import (
    Flask, render_template, request,
    redirect, url_for, session
)
from werkzeug.security import (
    generate_password_hash, check_password_hash
)
import pymysql

from db import get_db_connection

load_dotenv()

app = Flask(__name__)

app.secret_key = os.getenv("SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("SECRET_KEY is missing from the .env file.")

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=True
)
csrf = CSRFProtect(app)

limiter = Limiter(
    key_func=get_remote_address,
    app=app,
    default_limits=[]
)

app.config.update(
    MAIL_SERVER=os.getenv("MAIL_SERVER"),
    MAIL_PORT=int(os.getenv("MAIL_PORT", 587)),
    MAIL_USE_TLS=os.getenv("MAIL_USE_TLS", "True") == "True",
    MAIL_USERNAME=os.getenv("MAIL_USERNAME"),
    MAIL_PASSWORD=os.getenv("MAIL_PASSWORD"),
    MAIL_DEFAULT_SENDER=os.getenv("MAIL_DEFAULT_SENDER")
)

@app.before_request
def check_student_account_status():

    student_id = session.get("student_id")

    if student_id is None:
        return None

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT is_active
            FROM students
            WHERE student_id = %s
        """, (student_id,))

        student = cursor.fetchone()

        if not student or not student["is_active"]:
            session.clear()

            return redirect(url_for("login"))

    finally:
        cursor.close()
        connection.close()

    return None


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/admin/login", methods=["GET", "POST"])
@limiter.limit("5 per minute")
def admin_login():

    if "admin_id" in session and "student_id" not in session:
        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            cursor.execute("""
                SELECT admin_id, username, password_hash
                FROM admins
                WHERE username = %s
            """, (username,))

            admin = cursor.fetchone()

            if admin and check_password_hash(
                admin["password_hash"], password
            ):
                session.clear()

                session["admin_id"] = admin["admin_id"]
                session["admin_username"] = admin["username"]

                return redirect(url_for("admin_dashboard"))

            return render_template(
                "admin_login.html",
                error="Invalid username or password."
            )

        finally:
            cursor.close()
            connection.close()

    return render_template("admin_login.html")


@app.route("/admin/dashboard")
def admin_dashboard():
    if "admin_id" not in session or "student_id" in session:
        return redirect(url_for("admin_login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("SELECT COUNT(*) AS total FROM students")
        total_students = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM questions WHERE is_active = 1")
        total_questions = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM challenges")
        total_challenges = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM challenge_attempts
            WHERE submitted_at IS NOT NULL
        """)
        total_submissions = cursor.fetchone()["total"]

        return render_template(
            "admin_dashboard.html",
            admin_username=session.get("admin_username"),
            total_students=total_students,
            total_questions=total_questions,
            total_challenges=total_challenges,
            total_submissions=total_submissions
        )

    finally:
        cursor.close()
        connection.close()


@app.route("/admin/questions")
def admin_questions():
    if "admin_id" not in session or "student_id" in session:
        return redirect(url_for("admin_login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT
                question_id,
                title,
                topic,
                difficulty,
                marks,
                bug_type,
                is_active
            FROM questions
            ORDER BY question_id
        """)

        questions = cursor.fetchall()

        return render_template(
            "admin_questions.html",
            questions=questions
        )

    finally:
        cursor.close()
        connection.close()


@app.route("/admin/students")
def admin_students():

    if "admin_id" not in session or "student_id" in session:
        return redirect(url_for("admin_login"))

    search_query = request.args.get("q", "").strip()

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        if search_query:
            search_value = f"%{search_query}%"

            cursor.execute(
                """
                SELECT
                    student_id,
                    full_name,
                    roll_no,
                    email,
                    department,
                    year,
                    is_active,
                    created_at
                FROM students
                WHERE full_name LIKE %s
                   OR roll_no LIKE %s
                   OR email LIKE %s
                ORDER BY student_id DESC
                """,
                (search_value, search_value, search_value)
            )
        else:
            cursor.execute(
                """
                SELECT
                    student_id,
                    full_name,
                    roll_no,
                    email,
                    department,
                    year,
                    is_active,
                    created_at
                FROM students
                ORDER BY student_id DESC
                """
            )

        students = cursor.fetchall()

        return render_template(
            "admin_students.html",
            students=students,
            search_query=search_query
        )

    finally:
        cursor.close()
        connection.close()


@app.route("/admin/students/toggle/<int:student_id>", methods=["POST"])
def admin_toggle_student(student_id):

    if "admin_id" not in session or "student_id" in session:
        return redirect(url_for("admin_login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            SELECT is_active
            FROM students
            WHERE student_id = %s
            """,
            (student_id,)
        )

        student = cursor.fetchone()

        if not student:
            return "Student not found.", 404

        new_status = 0 if student["is_active"] else 1

        cursor.execute(
            """
            UPDATE students
            SET is_active = %s
            WHERE student_id = %s
            """,
            (new_status, student_id)
        )

        connection.commit()

        return redirect(url_for("admin_students"))

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()

@app.route("/admin/questions/add", methods=["GET", "POST"])
def admin_add_question():
    if "admin_id" not in session or "student_id" in session:
        return redirect(url_for("admin_login"))

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        topic = request.form.get("topic", "").strip()
        difficulty = request.form.get("difficulty", "").strip()
        marks = request.form.get("marks", "").strip()
        task_description = request.form.get("task_description", "").strip()
        buggy_code = request.form.get("buggy_code", "")
        expected_code = request.form.get("expected_code", "")
        expected_output = request.form.get("expected_output", "")
        bug_type = request.form.get("bug_type", "").strip()
        explanation = request.form.get("explanation", "").strip()

        if not all([title, topic, difficulty, marks, task_description,
                    buggy_code.strip(), expected_code.strip(),
                    expected_output.strip(), bug_type, explanation]):
            return render_template(
                "admin_question_form.html",
                question=request.form,
                page_title="Add Question",
                error="Please complete all fields.",
                form_action=url_for("admin_add_question")
            )

        try:
            marks = int(marks)
        except ValueError:
            return render_template(
                "admin_question_form.html",
                question=request.form,
                page_title="Add Question",
                error="Marks must be a whole number.",
                form_action=url_for("admin_add_question")
            )

        allowed_marks = {"Easy": 1, "Medium": 2, "Hard": 3}
        if difficulty not in allowed_marks or marks != allowed_marks[difficulty]:
            return render_template(
                "admin_question_form.html",
                question=request.form,
                page_title="Add Question",
                error="Marks must match the selected difficulty: Easy=1, Medium=2, Hard=3.",
                form_action=url_for("admin_add_question")
            )

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            connection.begin()

            cursor.execute("""
                INSERT INTO questions (
                    title, topic, difficulty, marks,
                    task_description, buggy_code, expected_code,
                    expected_output, bug_type, explanation,
                    version, is_active
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 1, 1)
            """, (
                title, topic, difficulty, marks,
                task_description, buggy_code, expected_code,
                expected_output, bug_type, explanation
            ))

            question_id = cursor.lastrowid

            cursor.execute("""
                INSERT INTO question_versions (
                    question_id, version, title, task_description,
                    buggy_code, expected_code, expected_output,
                    explanation, marks, topic, difficulty, bug_type
                )
                VALUES (%s, 1, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                question_id, title, task_description,
                buggy_code, expected_code, expected_output,
                explanation, marks, topic, difficulty, bug_type
            ))

            connection.commit()
            return redirect(url_for("admin_questions"))

        except Exception as e:
            connection.rollback()
            print("Add question error:", e)
            return "Unable to add question. Check the Flask terminal.", 500

        finally:
            cursor.close()
            connection.close()

    return render_template(
        "admin_question_form.html",
        question={},
        page_title="Add Question",
        error=None,
        form_action=url_for("admin_add_question")
    )


@app.route("/admin/questions/edit/<int:question_id>", methods=["GET", "POST"])
def admin_edit_question(question_id):
    if "admin_id" not in session or "student_id" in session:
        return redirect(url_for("admin_login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT *
            FROM questions
            WHERE question_id = %s
        """, (question_id,))

        question = cursor.fetchone()

        if not question:
            return "Question not found.", 404

        if request.method == "POST":
            title = request.form.get("title", "").strip()
            topic = request.form.get("topic", "").strip()
            difficulty = request.form.get("difficulty", "").strip()
            marks = request.form.get("marks", "").strip()
            task_description = request.form.get("task_description", "").strip()
            buggy_code = request.form.get("buggy_code", "")
            expected_code = request.form.get("expected_code", "")
            expected_output = request.form.get("expected_output", "")
            bug_type = request.form.get("bug_type", "").strip()
            explanation = request.form.get("explanation", "").strip()

            form_question = request.form.to_dict()

            if not all([title, topic, difficulty, marks, task_description,
                        buggy_code.strip(), expected_code.strip(),
                        expected_output.strip(), bug_type, explanation]):
                return render_template(
                    "admin_question_form.html",
                    question=form_question,
                    page_title="Edit Question",
                    error="Please complete all fields.",
                    form_action=url_for(
                        "admin_edit_question",
                        question_id=question_id
                    )
                )

            try:
                marks = int(marks)
            except ValueError:
                return render_template(
                    "admin_question_form.html",
                    question=form_question,
                    page_title="Edit Question",
                    error="Marks must be a whole number.",
                    form_action=url_for(
                        "admin_edit_question",
                        question_id=question_id
                    )
                )

            allowed_marks = {"Easy": 1, "Medium": 2, "Hard": 3}
            if difficulty not in allowed_marks or marks != allowed_marks[difficulty]:
                return render_template(
                    "admin_question_form.html",
                    question=form_question,
                    page_title="Edit Question",
                    error="Marks must match the selected difficulty: Easy=1, Medium=2, Hard=3.",
                    form_action=url_for(
                        "admin_edit_question",
                        question_id=question_id
                    )
                )

            connection.begin()

            new_version = question["version"] + 1

            cursor.execute("""
                INSERT INTO question_versions (
                    question_id, version, title, task_description,
                    buggy_code, expected_code, expected_output,
                    explanation, marks, topic, difficulty, bug_type
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                question_id, new_version, title, task_description,
                buggy_code, expected_code, expected_output,
                explanation, marks, topic, difficulty, bug_type
            ))

            cursor.execute("""
                UPDATE questions
                SET title = %s,
                    topic = %s,
                    difficulty = %s,
                    marks = %s,
                    task_description = %s,
                    buggy_code = %s,
                    expected_code = %s,
                    expected_output = %s,
                    bug_type = %s,
                    explanation = %s,
                    version = %s
                WHERE question_id = %s
            """, (
                title, topic, difficulty, marks,
                task_description, buggy_code, expected_code,
                expected_output, bug_type, explanation,
                new_version, question_id
            ))

            connection.commit()
            return redirect(url_for("admin_questions"))

        return render_template(
            "admin_question_form.html",
            question=question,
            page_title="Edit Question",
            error=None,
            form_action=url_for(
                "admin_edit_question",
                question_id=question_id
            )
        )

    except Exception as e:
        connection.rollback()
        print("Edit question error:", e)
        return "Unable to edit question. Check the Flask terminal.", 500

    finally:
        cursor.close()
        connection.close()


@app.route("/admin/questions/toggle/<int:question_id>", methods=["POST"])
def admin_toggle_question(question_id):

    if "admin_id" not in session or "student_id" in session:
        return redirect(url_for("admin_login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT is_active FROM questions WHERE question_id = %s",
            (question_id,)
        )

        question = cursor.fetchone()

        if not question:
            return "Question not found.", 404

        new_status = 0 if question["is_active"] else 1

        cursor.execute(
            """
            UPDATE questions
            SET is_active = %s
            WHERE question_id = %s
            """,
            (new_status, question_id)
        )

        connection.commit()

        return redirect(url_for("admin_questions"))

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()

    session.pop("admin_id", None)
    session.pop("admin_username", None)
    return redirect(url_for("admin_login"))

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        full_name = request.form.get("full_name", "").strip()
        roll_no = request.form.get("roll_no", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        department = request.form.get("department", "")
        year = request.form.get("year", "")

        allowed_departments = [
            "MCA", "MBA", "M.Sc Computer Science",
            "M.Sc IT", "BCA", "B.Sc Computer Science", "Other"
        ]

        allowed_years = ["1st Year", "2nd Year", "3rd Year"]

        if not all([full_name, roll_no, email, password,
                    department, year]):
            return render_template(
                "register.html",
                message="Please fill in all fields."
            )

        if len(password) < 8:
            return render_template(
                "register.html",
                message="Password must contain at least 8 characters."
            )

        if department not in allowed_departments or year not in allowed_years:
            return render_template(
                "register.html",
                message="Please select valid department and year."
            )

        password_hash = generate_password_hash(password)

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            cursor.execute("""
                INSERT INTO students
                (full_name, roll_no, email, password_hash, department, year)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                full_name, roll_no, email,
                password_hash, department, year
            ))

            connection.commit()

            return redirect(url_for("login"))

        except pymysql.err.IntegrityError:
            connection.rollback()
            return render_template(
                "register.html",
                message="This roll number or email is already registered."
            )

        finally:
            cursor.close()
            connection.close()

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute")
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            cursor.execute("""
                SELECT
                    student_id,
                    full_name,
                    password_hash,
                    is_active
                FROM students
                WHERE email = %s
            """, (email,))

            student = cursor.fetchone()

            if student and check_password_hash(
                student["password_hash"], password
            ):

                if not student["is_active"]:
                    return render_template(
                        "login.html",
                        message="Your account has been deactivated. Please contact the staff."
                    )

                session.clear()
                session["student_id"] = student["student_id"]
                session["student_name"] = student["full_name"]

                return redirect(url_for("dashboard"))

            return render_template(
                "login.html",
                message="Invalid email or password."
            )

        finally:
            cursor.close()
            connection.close()

    return render_template("login.html")



@app.route("/dashboard")
def dashboard():

    if "student_id" not in session or "admin_id" in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT full_name, roll_no, email, department, year
            FROM students
            WHERE student_id = %s
        """, (session["student_id"],))

        student = cursor.fetchone()

        cursor.execute("""
            SELECT COUNT(*) AS total_attempts,
                   COALESCE(SUM(marks_obtained), 0) AS total_marks
            FROM challenge_attempts
            WHERE student_id = %s
              AND status IN ('submitted', 'time_expired')
        """, (session["student_id"],))

        stats = cursor.fetchone()

    finally:
        cursor.close()
        connection.close()

    return render_template(
        "dashboard.html",
        student=student,
        stats=stats
    )


@app.route("/challenge/start")
def start_challenge():

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT challenge_id, duration_minutes, max_attempts
            FROM challenges
            WHERE is_active = TRUE
              AND (start_date IS NULL OR start_date <= NOW())
              AND (end_date IS NULL OR end_date >= NOW())
            ORDER BY challenge_id DESC
            LIMIT 1
        """)

        challenge = cursor.fetchone()

        if not challenge:
            return "No active challenge available."

        student_id = session["student_id"]
        challenge_id = challenge["challenge_id"]

        # Resume an existing unfinished attempt.
        cursor.execute("""
            SELECT attempt_id
            FROM challenge_attempts
            WHERE student_id = %s
              AND challenge_id = %s
              AND status = 'in_progress'
            ORDER BY attempt_id DESC
            LIMIT 1
        """, (student_id, challenge_id))

        existing = cursor.fetchone()

        if existing:
            return redirect(url_for(
                "challenge_question",
                attempt_id=existing["attempt_id"],
                question_order=1
            ))

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM challenge_attempts
            WHERE student_id = %s AND challenge_id = %s
        """, (student_id, challenge_id))

        attempt_count = cursor.fetchone()["total"]

        if attempt_count >= challenge["max_attempts"]:
            return "You have used all your allowed attempts."

        cursor.execute("""
            SELECT question_id, version
            FROM questions
            WHERE is_active = TRUE
            ORDER BY RAND()
            LIMIT 25
        """)

        questions = cursor.fetchall()

        if len(questions) < 25:
            return "At least 25 active questions are required."
            random.shuffle(questions)

        connection.begin()

        cursor.execute("""
            INSERT INTO challenge_attempts
            (challenge_id, student_id, attempt_number,
             started_at, deadline)
            VALUES (%s, %s, %s, NOW(),
                    DATE_ADD(NOW(), INTERVAL %s MINUTE))
        """, (
            challenge_id,
            student_id,
            attempt_count + 1,
            challenge["duration_minutes"]
        ))

        attempt_id = cursor.lastrowid

        for order, question in enumerate(questions, start=1):
            cursor.execute("""
                INSERT INTO challenge_answers
                (attempt_id, question_id, question_version,
                 question_order, is_visited)
                VALUES (%s, %s, %s, %s, %s)
            """, (
                attempt_id,
                question["question_id"],
                question["version"],
                order,
                order == 1
            ))

        connection.commit()

        return redirect(url_for(
            "challenge_question",
            attempt_id=attempt_id,
            question_order=1
        ))

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


@app.route("/challenge/<int:attempt_id>/<int:question_order>")
def challenge_question(attempt_id, question_order):

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT *
            FROM challenge_attempts
            WHERE attempt_id = %s AND student_id = %s
        """, (attempt_id, session["student_id"]))

        attempt = cursor.fetchone()

        if not attempt or attempt["status"] != "in_progress":
            return "Challenge attempt not available.", 404

        # Check whether the challenge time has expired.
        cursor.execute("""
            SELECT deadline <= NOW() AS expired
            FROM challenge_attempts
            WHERE attempt_id = %s
        """, (attempt_id,))

        if cursor.fetchone()["expired"]:
            return redirect(url_for(
                "submit_challenge",
                attempt_id=attempt_id
            ))

        # Calculate the remaining challenge time in seconds.
        cursor.execute("""
            SELECT TIMESTAMPDIFF(SECOND, NOW(), deadline)
            AS remaining_seconds
            FROM challenge_attempts
            WHERE attempt_id = %s
        """, (attempt_id,))

        remaining_seconds = cursor.fetchone()["remaining_seconds"]

        if not 1 <= question_order <= 25:
            return "Invalid question number.", 404

        cursor.execute("""
            SELECT
                a.answer_id,
                a.question_id,
                a.question_order,
                a.submitted_code,
                v.title,
                v.topic,
                v.difficulty,
                v.marks,
                v.task_description,
                v.buggy_code,
                v.expected_output
            FROM challenge_answers a
            JOIN question_versions v
              ON v.question_id = a.question_id
             AND v.version = a.question_version
            WHERE a.attempt_id = %s
              AND a.question_order = %s
        """, (attempt_id, question_order))

        question = cursor.fetchone()

        if not question:
            return "Question not found.", 404

        cursor.execute("""
            UPDATE challenge_answers
            SET is_visited = TRUE
            WHERE answer_id = %s
        """, (question["answer_id"],))

        connection.commit()

        return render_template(
            "challenge_question.html",
            attempt=attempt,
            question=question,
            question_order=question_order,
            remaining_seconds=remaining_seconds
        )

    finally:
        cursor.close()
        connection.close()



@app.route("/run_code/<int:attempt_id>/<int:question_order>", methods=["POST"])
def run_code(attempt_id, question_order):

    if "student_id" not in session:
        return {"status": "error", "output": "", "error": "Please log in again."}, 401

    submitted_code = request.form.get("code", "")

    if not submitted_code.strip():
        return {
            "status": "error",
            "output": "",
            "error": "Please enter your corrected Python code."
        }, 400

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT a.answer_id, a.question_id, a.question_version,
                   qv.expected_output
            FROM challenge_answers a
            JOIN challenge_attempts ca
              ON ca.attempt_id = a.attempt_id
            JOIN question_versions qv
              ON qv.question_id = a.question_id
             AND qv.version = a.question_version
            WHERE ca.attempt_id = %s
              AND ca.student_id = %s
              AND ca.status = 'in_progress'
              AND a.question_order = %s
              AND ca.deadline > NOW()
        """, (
            attempt_id,
            session["student_id"],
            question_order
        ))

        answer = cursor.fetchone()

        if not answer:
            return {
                "status": "error",
                "output": "",
                "error": "Challenge unavailable or time expired."
            }, 403

        answer_id = answer["answer_id"]

        # Save the latest code before execution.
        cursor.execute("""
            UPDATE challenge_answers
            SET submitted_code = %s,
                is_visited = TRUE,
                last_saved_at = NOW()
            WHERE answer_id = %s
        """, (submitted_code, answer_id))

        start_time = time.perf_counter()
        result = run_python_code(submitted_code)
        execution_time_ms = round(
            (time.perf_counter() - start_time) * 1000
        )

        expected = (answer["expected_output"] or "").strip()
        actual = (result["output"] or "").strip()

        is_correct = (
            result["status"] == "success"
            and actual == expected
        )

        # Save execution result to the answer.
        cursor.execute("""
            UPDATE challenge_answers
            SET actual_output = %s,
                execution_status = %s
            WHERE answer_id = %s
        """, (
            result["output"],
            result["status"],
            answer_id
        ))

        # Record every execution.
        cursor.execute("""
            INSERT INTO code_run_history
            (answer_id, submitted_code, actual_output,
             error_message, execution_status, is_correct,
             execution_time_ms)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            answer_id,
            submitted_code,
            result["output"],
            result["error"],
            result["status"],
            is_correct,
            execution_time_ms
        ))

        connection.commit()

        return {
            "status": result["status"],
            "output": result["output"],
            "error": result["error"]
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


@app.route("/save_answer/<int:attempt_id>/<int:question_order>", methods=["POST"])
def save_answer(attempt_id, question_order):

    if "student_id" not in session:
        return {"status": "error", "message": "Please log in again."}, 401

    submitted_code = request.form.get("code", "")

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            UPDATE challenge_answers a
            JOIN challenge_attempts ca
              ON ca.attempt_id = a.attempt_id
            SET a.submitted_code = %s,
                a.is_visited = TRUE,
                a.last_saved_at = NOW()
            WHERE ca.attempt_id = %s
              AND ca.student_id = %s
              AND ca.status = 'in_progress'
              AND ca.deadline > NOW()
              AND a.question_order = %s
        """, (
            submitted_code,
            attempt_id,
            session["student_id"],
            question_order
        ))

        if cursor.rowcount == 0:
            connection.rollback()
            return {
                "status": "error",
                "message": "Unable to save. Challenge may have expired."
            }, 403

        connection.commit()

        return {"status": "success", "message": "Answer saved."}

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


@app.route("/submit_challenge/<int:attempt_id>", methods=["GET", "POST"])
def submit_challenge(attempt_id):

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT attempt_id, deadline, status, submitted_at
            FROM challenge_attempts
            WHERE attempt_id = %s
              AND student_id = %s
        """, (attempt_id, session["student_id"]))

        attempt = cursor.fetchone()

        if not attempt:
            return "Challenge not found.", 404

        if attempt["submitted_at"] is not None:
            return redirect(url_for("challenge_result", attempt_id=attempt_id))

        if attempt["status"] not in ("in_progress", "time_expired"):
            return "This challenge cannot be submitted.", 403

        cursor.execute("""
            SELECT a.answer_id, a.question_id,
                   a.question_version, a.submitted_code,
                   qv.expected_output, qv.marks
            FROM challenge_answers a
            JOIN question_versions qv
              ON qv.question_id = a.question_id
             AND qv.version = a.question_version
            WHERE a.attempt_id = %s
            ORDER BY a.question_order
        """, (attempt_id,))

        answers = cursor.fetchall()

        if len(answers) != 25:
            return "Challenge must contain exactly 25 questions.", 400

        results = []
        marks_obtained = 0
        total_marks = 0

        # Execute and grade every saved answer.
        for answer in answers:

            code = answer["submitted_code"] or ""
            expected = (answer["expected_output"] or "").strip()
            marks = answer["marks"]

            total_marks += marks

            if not code.strip():
                results.append({
                    "answer_id": answer["answer_id"],
                    "code": "",
                    "output": "",
                    "error": "",
                    "status": "unanswered",
                    "correct": False,
                    "marks": 0,
                    "execution_time": 0
                })
                continue

            start_time = time.perf_counter()
            execution = run_python_code(code)
            execution_time = round(
                (time.perf_counter() - start_time) * 1000
            )

            actual = (execution["output"] or "").strip()

            correct = (
                execution["status"] == "success"
                and actual == expected
            )

            awarded = marks if correct else 0
            marks_obtained += awarded

            results.append({
                "answer_id": answer["answer_id"],
                "code": code,
                "output": execution["output"],
                "error": execution["error"],
                "status": execution["status"],
                "correct": correct,
                "marks": awarded,
                "execution_time": execution_time
            })

        # Save all grading results.
        for result in results:

            cursor.execute("""
                UPDATE challenge_answers
                SET actual_output = %s,
                    execution_status = %s,
                    is_correct = %s,
                    marks_awarded = %s
                WHERE answer_id = %s
            """, (
                result["output"],
                result["status"],
                result["correct"],
                result["marks"],
                result["answer_id"]
            ))

            if result["code"]:
                cursor.execute("""
                    INSERT INTO code_run_history
                    (answer_id, submitted_code, actual_output,
                     error_message, execution_status, is_correct,
                     execution_time_ms)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (
                    result["answer_id"],
                    result["code"],
                    result["output"],
                    result["error"],
                    result["status"],
                    result["correct"],
                    result["execution_time"]
                ))

        cursor.execute("""
            UPDATE challenge_attempts
            SET status = CASE
                    WHEN deadline <= NOW() THEN 'time_expired'
                    ELSE 'submitted'
                END,
                submitted_at = NOW(),
                total_marks = %s,
                marks_obtained = %s
            WHERE attempt_id = %s
        """, (total_marks, marks_obtained, attempt_id))

        connection.commit()

        return redirect(url_for(
            "challenge_result",
            attempt_id=attempt_id
        ))

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()


@app.route("/challenge/result/<int:attempt_id>")
def challenge_result(attempt_id):

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT total_marks, marks_obtained, status
            FROM challenge_attempts
            WHERE attempt_id = %s
              AND student_id = %s
              AND submitted_at IS NOT NULL
        """, (attempt_id, session["student_id"]))

        result = cursor.fetchone()

        if not result:
            return "Result not available.", 404

        cursor.execute("""
            SELECT
                COUNT(*) AS total_questions,
                SUM(CASE WHEN is_correct = TRUE THEN 1 ELSE 0 END)
                    AS correct_count,
                SUM(CASE WHEN submitted_code IS NULL
                         OR submitted_code = '' THEN 1 ELSE 0 END)
                    AS unanswered_count
            FROM challenge_answers
            WHERE attempt_id = %s
        """, (attempt_id,))

        stats = cursor.fetchone()

        stats["incorrect_count"] = (
            stats["total_questions"]
            - stats["correct_count"]
            - stats["unanswered_count"]
        )

    finally:
        cursor.close()
        connection.close()

    return render_template(
        "challenge_result.html",
        result=result,
        stats=stats,
        attempt_id = attempt_id
    )


@app.route("/practice")
def practice():

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT question_id, title, topic, difficulty,
                   marks, task_description, buggy_code, expected_output
            FROM questions
            WHERE is_active = TRUE
            ORDER BY question_id
        """)

        questions = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    return render_template(
        "practice.html",
        questions=questions
    )


@app.route("/challenge/review/<int:attempt_id>")
def challenge_review(attempt_id):
    if "student_id" not in session:
        return redirect(url_for("login"))

    student_id = session["student_id"]

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        # Verify that this submitted attempt belongs to the logged-in student.
        cursor.execute("""
            SELECT attempt_id
            FROM challenge_attempts
            WHERE attempt_id = %s
              AND student_id = %s
              AND submitted_at IS NOT NULL
        """, (attempt_id, student_id))

        attempt = cursor.fetchone()

        if not attempt:
            return "Submitted challenge not found.", 404

        # Retrieve each answer with the exact question version used.
        cursor.execute("""
            SELECT
                ca.question_order,
                ca.submitted_code,
                ca.actual_output,
                ca.execution_status,
                ca.is_correct,
                ca.marks_awarded,
                q.title,
                q.task_description,
                q.buggy_code,
                q.expected_code,
                q.expected_output,
                q.explanation,
                q.marks
            FROM challenge_answers ca
            JOIN question_versions q
                ON ca.question_id = q.question_id
                AND ca.question_version = q.version
            WHERE ca.attempt_id = %s
            ORDER BY ca.question_order
        """, (attempt_id,))

        questions = cursor.fetchall()

        return render_template(
            "challenge_review.html",
            questions=questions,
            attempt_id=attempt_id
        )

    except Exception as e:
        connection.rollback()
        print("Review error:", e)
        return "Unable to load challenge review.", 500

    finally:
        cursor.close()
        connection.close()

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))

@app.route('/admin/submissions')
def admin_submissions():

    if 'admin_id' not in session or 'student_id' in session:
        return redirect(url_for('admin_login'))

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT
                ca.attempt_id,
                s.full_name,
                s.roll_no,
                c.challenge_name,
                ca.attempt_number,
                ca.started_at,
                ca.submitted_at,
                ca.status,
                ca.total_marks,
                ca.marks_obtained
            FROM challenge_attempts ca
            JOIN students s
                ON ca.student_id = s.student_id
            JOIN challenges c
                ON ca.challenge_id = c.challenge_id
            WHERE ca.submitted_at IS NOT NULL
            ORDER BY ca.submitted_at DESC
        """)

        submissions = cursor.fetchall()

        return render_template(
            'admin_submissions.html',
            submissions=submissions
        )

    finally:
        cursor.close()
        connection.close()


@app.route('/admin/challenges')
def admin_challenges():

    if 'admin_id' not in session or 'student_id' in session:
        return redirect(url_for('admin_login'))

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT
                challenge_id,
                challenge_name,
                description,
                duration_minutes,
                max_attempts,
                start_date,
                end_date,
                is_active
            FROM challenges
            ORDER BY challenge_id DESC
        """)

        challenges = cursor.fetchall()

        return render_template(
            'admin_challenges.html',
            challenges=challenges
        )

    finally:
        cursor.close()
        connection.close()


@app.route('/admin/challenges/add', methods=['GET', 'POST'])
def admin_challenge_add():

    if 'admin_id' not in session or 'student_id' in session:
        return redirect(url_for('admin_login'))

    if request.method == 'POST':

        challenge_name = request.form.get('challenge_name', '').strip()
        description = request.form.get('description', '').strip()
        duration_minutes = request.form.get('duration_minutes', type=int)
        max_attempts = request.form.get('max_attempts', type=int)
        start_date = request.form.get('start_date') or None
        end_date = request.form.get('end_date') or None

        if not challenge_name or not duration_minutes or not max_attempts:
            return "Please enter valid challenge details.", 400

        if duration_minutes <= 0 or max_attempts <= 0:
            return "Duration and maximum attempts must be greater than zero.", 400

        if start_date and end_date and start_date >= end_date:
            return "End date must be later than start date.", 400

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            cursor.execute("""
                INSERT INTO challenges (
                    challenge_name,
                    description,
                    duration_minutes,
                    max_attempts,
                    start_date,
                    end_date,
                    is_active
                )
                VALUES (%s, %s, %s, %s, %s, %s, 1)
            """, (
                challenge_name,
                description,
                duration_minutes,
                max_attempts,
                start_date,
                end_date
            ))

            connection.commit()

        except Exception:
            connection.rollback()
            raise

        finally:
            cursor.close()
            connection.close()

        return redirect(url_for('admin_challenges'))

    return render_template('admin_challenge_form.html')


@app.route('/admin/challenges/toggle/<int:challenge_id>', methods=['POST'])
def admin_challenge_toggle(challenge_id):

    if 'admin_id' not in session or 'student_id' in session:
        return redirect(url_for('admin_login'))

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT is_active
            FROM challenges
            WHERE challenge_id = %s
        """, (challenge_id,))

        challenge = cursor.fetchone()

        if challenge is None:
            return "Challenge not found.", 404

        new_status = 0 if challenge['is_active'] else 1

        cursor.execute("""
            UPDATE challenges
            SET is_active = %s
            WHERE challenge_id = %s
        """, (new_status, challenge_id))

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()

    return redirect(url_for('admin_challenges'))


@app.route('/admin/challenges/edit/<int:challenge_id>', methods=['GET', 'POST'])
def admin_challenge_edit(challenge_id):

    if 'admin_id' not in session or 'student_id' in session:
        return redirect(url_for('admin_login'))

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT *
            FROM challenges
            WHERE challenge_id = %s
        """, (challenge_id,))

        challenge = cursor.fetchone()

        if not challenge:
            return "Challenge not found.", 404

        if request.method == 'POST':

            challenge_name = request.form.get('challenge_name', '').strip()
            description = request.form.get('description', '').strip()
            duration = request.form.get('duration_minutes', type=int)
            max_attempts = request.form.get('max_attempts', type=int)
            start_date = request.form.get('start_date') or None
            end_date = request.form.get('end_date') or None

            if not challenge_name or not duration or not max_attempts:
                return "Please enter valid details.", 400

            if duration <= 0 or max_attempts <= 0:
                return "Invalid duration or attempts.", 400

            if start_date and end_date and start_date >= end_date:
                return "End date must be later than start date.", 400

            cursor.execute("""
                UPDATE challenges
                SET challenge_name = %s,
                    description = %s,
                    duration_minutes = %s,
                    max_attempts = %s,
                    start_date = %s,
                    end_date = %s
                WHERE challenge_id = %s
            """, (
                challenge_name,
                description,
                duration,
                max_attempts,
                start_date,
                end_date,
                challenge_id
            ))

            connection.commit()

            return redirect(url_for('admin_challenges'))

        return render_template(
            'admin_challenge_form.html',
            challenge=challenge
        )

    finally:
        cursor.close()
        connection.close()


@app.route('/admin/change-password', methods=['GET', 'POST'])
def admin_change_password():

    if 'admin_id' not in session or 'student_id' in session:
        return redirect(url_for('admin_login'))

    message = ""

    if request.method == 'POST':
        current_password = request.form.get('current_password', '')
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            cursor.execute("""
                SELECT password_hash
                FROM admins
                WHERE admin_id = %s
            """, (session['admin_id'],))

            admin = cursor.fetchone()

            if not admin or not check_password_hash(
                admin['password_hash'], current_password
            ):
                message = "Current password is incorrect."

            elif len(new_password) < 10:
                message = "New password must contain at least 10 characters."

            elif new_password != confirm_password:
                message = "New passwords do not match."

            elif current_password == new_password:
                message = "New password must be different from the current password."

            else:
                new_hash = generate_password_hash(new_password)

                cursor.execute("""
                    UPDATE admins
                    SET password_hash = %s
                    WHERE admin_id = %s
                """, (new_hash, session['admin_id']))

                connection.commit()
                message = "Password changed successfully."

        except Exception:
            connection.rollback()
            raise

        finally:
            cursor.close()
            connection.close()

    return render_template(
        'admin_change_password.html',
        message=message
    )

def send_password_reset_email(email, reset_link):
    message = EmailMessage()
    message["Subject"] = "CodeFix - Password Reset"
    message["From"] = app.config["MAIL_DEFAULT_SENDER"]
    message["To"] = email

    message.set_content(
        f"""Hello,

We received a request to reset your CodeFix password.

Click this link to reset it:
{reset_link}

This link expires in 15 minutes and can only be used once.

If you did not request this, ignore this email.
"""
    )

    with smtplib.SMTP(
        app.config["MAIL_SERVER"],
        app.config["MAIL_PORT"]
    ) as smtp:
        if app.config["MAIL_USE_TLS"]:
            smtp.starttls()

        smtp.login(
            app.config["MAIL_USERNAME"],
            app.config["MAIL_PASSWORD"]
        )
        smtp.send_message(message)


def request_password_reset(user_type):
    message = ""

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            if user_type == "student":
                cursor.execute(
                    "SELECT student_id FROM students WHERE email = %s",
                    (email,)
                )
            else:
                cursor.execute(
                    "SELECT admin_id FROM admins WHERE email = %s",
                    (email,)
                )

            account = cursor.fetchone()

            if account:
                user_id = (
                    account["student_id"]
                    if user_type == "student"
                    else account["admin_id"]
                )

                token = secrets.token_urlsafe(32)
                token_hash = hashlib.sha256(
                    token.encode()
                ).hexdigest()

                cursor.execute("""
                    UPDATE password_reset_tokens
                    SET used_at = NOW()
                    WHERE user_type = %s
                      AND user_id = %s
                      AND used_at IS NULL
                """, (user_type, user_id))

                cursor.execute("""
                    INSERT INTO password_reset_tokens
                    (user_type, user_id, token_hash, expires_at)
                    VALUES (%s, %s, %s, DATE_ADD(NOW(), INTERVAL 15 MINUTE))
                """, (user_type, user_id, token_hash))

                connection.commit()

                reset_link = url_for(
                    "reset_password",
                    token=token,
                    _external=True
                )

                try:
                    send_password_reset_email(email, reset_link)
                except Exception as error:
                    print("Password reset email error:", error)

            message = (
                "If an account exists with that email, "
                "a password reset link has been sent."
            )

        finally:
            cursor.close()
            connection.close()

    return render_template(
        "forgot_password.html",
        message=message,
        is_admin=(user_type == "admin")
    )


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    return request_password_reset("student")


@app.route("/admin/forgot-password", methods=["GET", "POST"])
def admin_forgot_password():
    return request_password_reset("admin")


@app.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    message = ""
    token_hash = hashlib.sha256(token.encode()).hexdigest()

    if request.method == "POST":
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        if new_password != confirm_password:
            message = "Passwords do not match."
        else:
            connection = get_db_connection()
            cursor = connection.cursor()

            try:
                connection.begin()

                cursor.execute("""
                    SELECT reset_id, user_type, user_id
                    FROM password_reset_tokens
                    WHERE token_hash = %s
                      AND used_at IS NULL
                      AND expires_at > NOW()
                    FOR UPDATE
                """, (token_hash,))

                reset = cursor.fetchone()

                if not reset:
                    message = "This reset link is invalid or expired."
                else:
                    minimum_length = (
                        10 if reset["user_type"] == "admin" else 8
                    )

                    if len(new_password) < minimum_length:
                        message = (
                            f"Password must contain at least "
                            f"{minimum_length} characters."
                        )
                    else:
                        password_hash = generate_password_hash(new_password)

                        if reset["user_type"] == "student":
                            cursor.execute("""
                                UPDATE students
                                SET password_hash = %s
                                WHERE student_id = %s
                            """, (password_hash, reset["user_id"]))
                        else:
                            cursor.execute("""
                                UPDATE admins
                                SET password_hash = %s
                                WHERE admin_id = %s
                            """, (password_hash, reset["user_id"]))

                        cursor.execute("""
                            UPDATE password_reset_tokens
                            SET used_at = NOW()
                            WHERE reset_id = %s
                        """, (reset["reset_id"],))

                        connection.commit()
                        return render_template(
                            "password_reset_success.html",
                            is_admin=(reset["user_type"] == "admin")
                        )

                connection.rollback()

            except Exception:
                connection.rollback()
                raise

            finally:
                cursor.close()
                connection.close()

    return render_template(
        "reset_password.html",
        message=message
    )

if __name__ == "__main__":
    app.run(debug=False)
    