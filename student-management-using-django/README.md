# College System MVP

A Django-based College Management System for managing:

- Students
- Staff
- Courses
- Subjects
- Attendance
- Sessions
- Feedback
- Leave Management

## Features

### Admin
- Add / Manage Students
- Add / Manage Staff
- Add / Manage Courses
- Add / Manage Subjects
- Manage Academic Sessions
- View Attendance
- Review Feedback
- Approve / Reject Leave Requests

### Staff
- Take Attendance
- Update Results
- Apply Leave
- Send Feedback

### Student
- View Attendance
- View Results
- Apply Leave
- Send Feedback

---

## Technology Stack

- Python 3.14
- Django 4.2.16
- SQLite
- HTML
- Bootstrap
- AdminLTE

---

## Project Structure

```text
student-management-using-django/
├── main_app/
├── student_management_system/
├── manage.py
├── requirements.txt
├── README.md
└── .gitignore
```

## Local Setup

### Clone Repository

```bash
git clone <your-repository-url>
cd student-management-using-django
```

### Create Virtual Environment

```bash
python -m venv venv
```

### Activate Virtual Environment

Windows:

```bash
venv\Scripts\activate
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Run Database Migrations

```bash
python manage.py migrate
```

### Create Admin User

```bash
python manage.py createsuperuser
```

### Run Application

```bash
python manage.py runserver
```

Application URL:

```text
http://127.0.0.1:8000
```

---

## Default Database

The project uses SQLite for local development.

Database file:

```text
db.sqlite3
```

This file is excluded from Git and will be created automatically after migrations.

---

## Screenshots

Add screenshots from:

```text
ss/
```

---

## Author

Amit Kr Jha

Platform Engineer | Cloud | DevOps | SaaS Platform Engineering

---

## License

MIT