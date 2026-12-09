
from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from pathlib import Path

app = Flask(__name__)
app.secret_key = "lifeos-development-key-change-before-deployment"

DATABASE = Path(app.instance_path) / "lifeos.db"


def get_db_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    connection = get_db_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS schedule_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            activity_date TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending'
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            due_date TEXT NOT NULL,
            priority TEXT NOT NULL DEFAULT 'Medium',
            status TEXT NOT NULL DEFAULT 'Pending'
        )
    """)


    schedule_columns = connection.execute(
        "PRAGMA table_info(schedule_items)"
    ).fetchall()

    column_names = [column["name"] for column in schedule_columns]

    if "description" not in column_names:
        connection.execute(
            "ALTER TABLE schedule_items ADD COLUMN description TEXT DEFAULT ''"
        )

    connection.commit()
    connection.close()


@app.route("/")
def home():
    connection = get_db_connection()

    total_tasks = connection.execute(
        "SELECT COUNT(*) FROM tasks"
    ).fetchone()[0]

    completed_tasks = connection.execute(
        "SELECT COUNT(*) FROM tasks WHERE status = 'Completed'"
    ).fetchone()[0]

    pending_tasks = connection.execute(
        "SELECT COUNT(*) FROM tasks WHERE status = 'Pending'"
    ).fetchone()[0]

    overdue_tasks = connection.execute(
        """
        SELECT COUNT(*) FROM tasks
        WHERE status = 'Pending'
          AND due_date < date('now', 'localtime')
        """
    ).fetchone()[0]

    upcoming_tasks = connection.execute(
        """
        SELECT title, category, due_date, priority, status
        FROM tasks
        WHERE status = 'Pending'
          AND due_date >= date('now', 'localtime')
        ORDER BY due_date ASC
        LIMIT 5
        """
    ).fetchall()

    todays_activities = connection.execute(
        """
        SELECT title, description, start_time, end_time, status
        FROM schedule_items
        WHERE activity_date = date('now', 'localtime')
        ORDER BY start_time ASC
        """
    ).fetchall()

    upcoming_activities = connection.execute(
        """
        SELECT title, activity_date, start_time, end_time, status
        FROM schedule_items
        WHERE activity_date > date('now', 'localtime')
          AND status = 'Pending'
        ORDER BY activity_date ASC, start_time ASC
        LIMIT 5
        """
    ).fetchall()

    connection.close()

    return render_template(
        "index.html",
        total_tasks=total_tasks,
        completed_tasks=completed_tasks,
        pending_tasks=pending_tasks,
        overdue_tasks=overdue_tasks,
        upcoming_tasks=upcoming_tasks,
        todays_activities=todays_activities,
        upcoming_activities=upcoming_activities
    )


@app.route("/schedule")
def schedule():
    connection = get_db_connection()

    activities = connection.execute("""
        SELECT * FROM schedule_items
        ORDER BY activity_date ASC, start_time ASC
    """).fetchall()

    connection.close()

    return render_template("schedule.html", activities=activities)



@app.route("/tasks")
def tasks():
    connection = get_db_connection()

    task_list = connection.execute("""
        SELECT * FROM tasks
        ORDER BY due_date ASC, id DESC
    """).fetchall()

    connection.close()

    return render_template("tasks.html", tasks=task_list)


@app.route("/tasks/add", methods=["POST"])
def add_task():
    title = request.form.get("title", "").strip()
    category = request.form.get("category", "").strip()
    due_date = request.form.get("due_date", "")
    priority = request.form.get("priority", "Medium")

    allowed_categories = {
        "Personal",
        "KMTC Attachment",
        "Education",
        "DIGITALK BATA SHOP",
        "JG Logistics",
        "NOVA AI"
    }

    allowed_priorities = {"Low", "Medium", "High"}

    if not title or not category or not due_date:
        flash("Please fill in all task fields.")
        return redirect(url_for("tasks"))

    if category not in allowed_categories:
        flash("Please choose a valid task category.")
        return redirect(url_for("tasks"))

    if priority not in allowed_priorities:
        flash("Please choose a valid priority.")
        return redirect(url_for("tasks"))

    connection = get_db_connection()

    connection.execute("""
        INSERT INTO tasks (title, category, due_date, priority)
        VALUES (?, ?, ?, ?)
    """, (title, category, due_date, priority))

    connection.commit()
    connection.close()

    flash("Task added successfully.")
    return redirect(url_for("tasks"))


@app.route("/schedule/add", methods=["POST"])
def add_schedule():
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    activity_date = request.form.get("activity_date", "")
    start_time = request.form.get("start_time", "")
    end_time = request.form.get("end_time", "")

    if not all([title, activity_date, start_time, end_time]):
        flash("Please fill in all required fields.")
        return redirect(url_for("schedule"))

    if end_time <= start_time:
        flash("The end time must be later than the start time.")
        return redirect(url_for("schedule"))

    connection = get_db_connection()

    conflicting_activity = connection.execute("""
        SELECT title, start_time, end_time
        FROM schedule_items
        WHERE activity_date = ?
          AND start_time < ?
          AND end_time > ?
        LIMIT 1
    """, (activity_date, end_time, start_time)).fetchone()

    if conflicting_activity:
        connection.close()
        flash(
            f"Schedule conflict: '{conflicting_activity['title']}' "
            f"already runs from {conflicting_activity['start_time']} "
            f"to {conflicting_activity['end_time']}."
        )
        return redirect(url_for("schedule"))

    connection.execute("""
        INSERT INTO schedule_items
        (title, description, activity_date, start_time, end_time)
        VALUES (?, ?, ?, ?, ?)
    """, (title, description, activity_date, start_time, end_time))

    connection.commit()
    connection.close()

    flash("Activity saved successfully.")
    return redirect(url_for("schedule"))



@app.route("/tasks/complete/<int:task_id>", methods=["POST"])
def complete_task(task_id):
    connection = get_db_connection()

    task = connection.execute(
        "SELECT id, status FROM tasks WHERE id = ?",
        (task_id,)
    ).fetchone()

    if task is None:
        connection.close()
        flash("Task not found.")
        return redirect(url_for("tasks"))

    new_status = (
        "Pending" if task["status"] == "Completed"
        else "Completed"
    )

    connection.execute(
        "UPDATE tasks SET status = ? WHERE id = ?",
        (new_status, task_id)
    )

    connection.commit()
    connection.close()

    flash("Task status updated.")
    return redirect(url_for("tasks"))


@app.route("/tasks/delete/<int:task_id>", methods=["POST"])
def delete_task(task_id):
    connection = get_db_connection()

    connection.execute(
        "DELETE FROM tasks WHERE id = ?",
        (task_id,)
    )

    connection.commit()
    connection.close()

    flash("Task deleted successfully.")
    return redirect(url_for("tasks"))



@app.route("/schedule/complete/<int:activity_id>", methods=["POST"])
def complete_schedule(activity_id):
    connection = get_db_connection()

    activity = connection.execute(
        "SELECT id, status FROM schedule_items WHERE id = ?",
        (activity_id,)
    ).fetchone()

    if activity is None:
        connection.close()
        flash("Activity not found.")
        return redirect(url_for("schedule"))

    new_status = (
        "Pending" if activity["status"] == "Completed"
        else "Completed"
    )

    connection.execute(
        "UPDATE schedule_items SET status = ? WHERE id = ?",
        (new_status, activity_id)
    )

    connection.commit()
    connection.close()

    flash("Activity status updated.")
    return redirect(url_for("schedule"))


@app.route("/schedule/delete/<int:activity_id>", methods=["POST"])
def delete_schedule(activity_id):
    connection = get_db_connection()

    connection.execute(
        "DELETE FROM schedule_items WHERE id = ?",
        (activity_id,)
    )

    connection.commit()
    connection.close()

    flash("Activity deleted successfully.")
    return redirect(url_for("schedule"))


initialize_database()


if __name__ == "__main__":
    app.run(debug=True)
