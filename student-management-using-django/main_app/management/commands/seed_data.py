"""Populate the database with realistic demo data.

Usage:
    python manage.py seed_data            # add demo data
    python manage.py seed_data --flush     # wipe demo data first, then add
    python manage.py seed_data --students 30 --staff 6

Creates an admin/HOD account, courses, sessions, staff, students, subjects,
attendance records and results so the application can be demoed end-to-end.

Default login for every seeded account is password "Password123".
"""

import datetime
import random

from django.core.management.base import BaseCommand
from django.db import transaction

from main_app.models import (
    Attendance,
    AttendanceReport,
    Course,
    CustomUser,
    FeedbackStaff,
    FeedbackStudent,
    LeaveReportStaff,
    LeaveReportStudent,
    Session,
    Staff,
    StaffRating,
    Student,
    StudentResult,
    Subject,
)

DEFAULT_PASSWORD = "Password123"
PLACEHOLDER_PIC = "media/default.png"

COURSES = [
    "Computer Science",
    "Mechanical Engineering",
    "Business Administration",
    "Electrical Engineering",
    "Civil Engineering",
    "Economics",
    "Psychology",
    "Data Science",
]

SUBJECTS_BY_COURSE = {
    "Computer Science": ["Algorithms", "Databases", "Operating Systems", "Web Development"],
    "Mechanical Engineering": ["Thermodynamics", "Fluid Mechanics", "Machine Design"],
    "Business Administration": ["Marketing", "Accounting", "Organisational Behaviour"],
    "Electrical Engineering": ["Circuit Theory", "Signals & Systems", "Power Electronics"],
    "Civil Engineering": ["Structural Analysis", "Geotechnics", "Surveying"],
    "Economics": ["Microeconomics", "Macroeconomics", "Econometrics"],
    "Psychology": ["Cognitive Psychology", "Social Psychology", "Research Methods"],
    "Data Science": ["Statistics", "Machine Learning", "Data Visualisation"],
}

FIRST_NAMES = [
    "Aarav", "Diya", "Kabir", "Anaya", "Vivaan", "Ishaan", "Myra", "Reyansh",
    "Saanvi", "Aditya", "Riya", "Arjun", "Aisha", "Rohan", "Neha", "Karan",
    "Pooja", "Sanjay", "Meera", "Dev", "Tara", "Nikhil", "Sara", "Aryan",
]
LAST_NAMES = [
    "Sharma", "Verma", "Patel", "Reddy", "Nair", "Iyer", "Singh", "Gupta",
    "Mehta", "Bose", "Kapoor", "Rao", "Chopra", "Das", "Malhotra", "Joshi",
]


class Command(BaseCommand):
    help = "Seed the database with demo data (courses, staff, students, subjects, attendance, results)."

    def add_arguments(self, parser):
        parser.add_argument("--students", type=int, default=20, help="Number of students to create.")
        parser.add_argument("--staff", type=int, default=5, help="Number of staff to create.")
        parser.add_argument(
            "--flush",
            action="store_true",
            help="Delete existing non-superuser data before seeding.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        # Make the run reproducible so demos look the same every time.
        random.seed(42)

        if options["flush"]:
            self._flush()

        admin = self._create_admin()
        courses = self._create_courses()
        sessions = self._create_sessions()
        staff = self._create_staff(courses, options["staff"])
        subjects = self._create_subjects(staff)
        students = self._create_students(courses, sessions, options["students"])
        self._create_attendance(subjects, sessions, students)
        self._create_results(subjects, students)
        self._create_ratings(staff, students)
        self._create_leave_and_feedback(staff, students)

        self.stdout.write(self.style.SUCCESS("\nDemo data created successfully."))
        self.stdout.write(
            "  HOD/Admin login : admin@example.com / {}".format(DEFAULT_PASSWORD)
        )
        self.stdout.write(
            "  Staff logins    : staff1@example.com .. staff{}@example.com / {}".format(
                len(staff), DEFAULT_PASSWORD
            )
        )
        self.stdout.write(
            "  Student logins  : student1@example.com .. student{}@example.com / {}".format(
                len(students), DEFAULT_PASSWORD
            )
        )

    # ------------------------------------------------------------------ #
    # helpers
    # ------------------------------------------------------------------ #
    def _flush(self):
        self.stdout.write("Flushing existing demo data...")
        # Deleting the CustomUsers cascades to Staff/Student/Admin profiles
        # and their dependent attendance, results, leave and feedback rows.
        CustomUser.objects.filter(is_superuser=False).delete()
        StaffRating.objects.all().delete()
        Subject.objects.all().delete()
        Course.objects.all().delete()
        Session.objects.all().delete()

    def _make_user(self, email, user_type, course=None, session=None):
        """Create a CustomUser of the given type, reusing it if it exists."""
        existing = CustomUser.objects.filter(email=email).first()
        if existing:
            return existing

        first = random.choice(FIRST_NAMES)
        last = random.choice(LAST_NAMES)
        user = CustomUser.objects.create_user(
            email=email,
            password=DEFAULT_PASSWORD,
            user_type=user_type,
            first_name=first,
            last_name=last,
            profile_pic=PLACEHOLDER_PIC,
        )
        user.gender = random.choice(["M", "F"])
        user.address = "{} Demo Street".format(random.randint(1, 200))
        # The post_save signal auto-creates the matching profile row; assign
        # its course/session before the final save so they persist.
        if user_type == 2 and course is not None:
            user.staff.course = course
        if user_type == 3:
            if course is not None:
                user.student.course = course
            if session is not None:
                user.student.session = session
        user.save()
        return user

    def _create_admin(self):
        admin = CustomUser.objects.filter(email="admin@example.com").first()
        if admin:
            return admin
        admin = CustomUser.objects.create_user(
            email="admin@example.com",
            password=DEFAULT_PASSWORD,
            user_type=1,
            first_name="System",
            last_name="Admin",
            profile_pic=PLACEHOLDER_PIC,
        )
        admin.gender = "M"
        admin.address = "Administration Block"
        admin.save()
        self.stdout.write("Created HOD/Admin account.")
        return admin

    def _create_courses(self):
        courses = []
        for name in COURSES:
            course, _ = Course.objects.get_or_create(name=name)
            courses.append(course)
        self.stdout.write("Created {} courses.".format(len(courses)))
        return courses

    def _create_sessions(self):
        sessions = []
        for start in (2023, 2024):
            session, _ = Session.objects.get_or_create(
                start_year=datetime.date(start, 6, 1),
                end_year=datetime.date(start + 1, 5, 31),
            )
            sessions.append(session)
        self.stdout.write("Created {} sessions.".format(len(sessions)))
        return sessions

    def _create_staff(self, courses, count):
        staff = []
        for i in range(1, count + 1):
            course = courses[(i - 1) % len(courses)]
            user = self._make_user("staff{}@example.com".format(i), 2, course=course)
            staff.append(user.staff)
        self.stdout.write("Created {} staff.".format(len(staff)))
        return staff

    def _create_subjects(self, staff):
        subjects = []
        for member in staff:
            course = member.course
            possible = SUBJECTS_BY_COURSE.get(course.name, ["General Studies"])
            name = random.choice(possible)
            subject, _ = Subject.objects.get_or_create(
                name=name, staff=member, course=course
            )
            subjects.append(subject)
        self.stdout.write("Created {} subjects.".format(len(subjects)))
        return subjects

    def _create_students(self, courses, sessions, count):
        students = []
        for i in range(1, count + 1):
            course = courses[(i - 1) % len(courses)]
            session = sessions[(i - 1) % len(sessions)]
            user = self._make_user(
                "student{}@example.com".format(i), 3, course=course, session=session
            )
            students.append(user.student)
        self.stdout.write("Created {} students.".format(len(students)))
        return students

    def _create_attendance(self, subjects, sessions, students):
        report_count = 0
        for subject in subjects:
            # Match students to this subject's course and a session they belong to.
            cohort = [s for s in students if s.course_id == subject.course_id]
            if not cohort:
                continue
            session = sessions[0]
            for day_offset in range(3):  # three attendance days per subject
                date = datetime.date(2024, 9, 2) + datetime.timedelta(days=day_offset)
                attendance, _ = Attendance.objects.get_or_create(
                    session=session, subject=subject, date=date
                )
                for student in cohort:
                    _, created = AttendanceReport.objects.get_or_create(
                        student=student,
                        attendance=attendance,
                        defaults={"status": random.random() > 0.2},
                    )
                    if created:
                        report_count += 1
        self.stdout.write("Created {} attendance reports.".format(report_count))

    def _create_results(self, subjects, students):
        result_count = 0
        for subject in subjects:
            cohort = [s for s in students if s.course_id == subject.course_id]
            for student in cohort:
                _, created = StudentResult.objects.get_or_create(
                    student=student,
                    subject=subject,
                    defaults={
                        "test": random.randint(10, 30),
                        "exam": random.randint(30, 70),
                    },
                )
                if created:
                    result_count += 1
        self.stdout.write("Created {} student results.".format(result_count))

    def _create_ratings(self, staff, students):
        rating_count = 0
        for student in students:
            # Staff who teach this student's course are the ones they can rate.
            cohort_staff = [m for m in staff if m.course_id == student.course_id]
            if not cohort_staff:
                continue
            # Pick a favourite among them.
            favourite = random.choice(cohort_staff)
            if student.favourite_staff_id != favourite.id:
                student.favourite_staff = favourite
                student.save(update_fields=["favourite_staff"])
            for member in cohort_staff:
                _, created = StaffRating.objects.get_or_create(
                    student=student,
                    staff=member,
                    defaults={
                        "rating": random.randint(3, 5),
                        "comment": "Great teaching." if member.id == favourite.id else "",
                    },
                )
                if created:
                    rating_count += 1
        self.stdout.write("Created {} staff ratings.".format(rating_count))

    def _create_leave_and_feedback(self, staff, students):
        for member in staff[:2]:
            LeaveReportStaff.objects.get_or_create(
                staff=member,
                date="2024-09-10",
                defaults={"message": "Attending a conference.", "status": 0},
            )
            FeedbackStaff.objects.get_or_create(
                staff=member,
                feedback="Requesting an additional projector for the lab.",
                defaults={"reply": ""},
            )
        for student in students[:3]:
            LeaveReportStudent.objects.get_or_create(
                student=student,
                date="2024-09-12",
                defaults={"message": "Medical leave.", "status": 0},
            )
            FeedbackStudent.objects.get_or_create(
                student=student,
                feedback="Could we get more practice problem sets?",
                defaults={"reply": ""},
            )
        self.stdout.write("Created sample leave applications and feedback.")
