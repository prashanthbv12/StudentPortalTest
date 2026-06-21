import datetime

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import reverse

from .models import (
    Admin,
    Attendance,
    AttendanceReport,
    Course,
    CustomUser,
    Session,
    Staff,
    StaffRating,
    Student,
    Subject,
)
from .validators import validate_password_strength


class CustomUserManagerTests(TestCase):
    def test_create_user_defaults(self):
        user = CustomUser.objects.create_user(
            email="staff@example.com",
            password="secret123",
            first_name="Jane",
            last_name="Doe",
            gender="F",
        )
        self.assertEqual(user.email, "staff@example.com")
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        # Password should be hashed, not stored in plaintext.
        self.assertNotEqual(user.password, "secret123")
        self.assertTrue(user.check_password("secret123"))

    def test_create_superuser(self):
        admin = CustomUser.objects.create_superuser(
            email="admin@example.com",
            password="rootpass",
            first_name="Super",
            last_name="Admin",
            gender="M",
        )
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)

    def test_email_is_normalized(self):
        user = CustomUser.objects.create_user(
            email="user@EXAMPLE.COM",
            password="pw",
            first_name="A",
            last_name="B",
            gender="M",
        )
        # normalize_email lowercases the domain portion.
        self.assertEqual(user.email, "user@example.com")


class ProfileSignalTests(TestCase):
    """The post_save signal should auto-create the matching profile row."""

    def _make_user(self, user_type, email):
        return CustomUser.objects.create_user(
            email=email,
            password="pw",
            first_name="First",
            last_name="Last",
            gender="M",
            user_type=user_type,
        )

    def test_hod_creates_admin_profile(self):
        user = self._make_user(1, "hod@example.com")
        self.assertTrue(Admin.objects.filter(admin=user).exists())

    def test_staff_creates_staff_profile(self):
        user = self._make_user(2, "staffprofile@example.com")
        self.assertTrue(Staff.objects.filter(admin=user).exists())

    def test_student_creates_student_profile(self):
        user = self._make_user(3, "studentprofile@example.com")
        self.assertTrue(Student.objects.filter(admin=user).exists())


class ModelStrTests(TestCase):
    def test_session_str(self):
        session = Session.objects.create(
            start_year=datetime.date(2024, 1, 1),
            end_year=datetime.date(2025, 1, 1),
        )
        self.assertEqual(str(session), "From 2024-01-01 to 2025-01-01")

    def test_course_str(self):
        course = Course.objects.create(name="Mathematics")
        self.assertEqual(str(course), "Mathematics")

    def test_customuser_str(self):
        user = CustomUser.objects.create_user(
            email="strtest@example.com",
            password="pw",
            first_name="John",
            last_name="Smith",
            gender="M",
        )
        self.assertEqual(str(user), "Smith, John")


class RelationshipTests(TestCase):
    def test_attendance_report_chain(self):
        session = Session.objects.create(
            start_year=datetime.date(2024, 1, 1),
            end_year=datetime.date(2025, 1, 1),
        )
        course = Course.objects.create(name="Physics")

        staff_user = CustomUser.objects.create_user(
            email="teacher@example.com", password="pw",
            first_name="Tea", last_name="Cher", gender="F", user_type=2,
        )
        staff = staff_user.staff
        staff.course = course
        staff.save()

        student_user = CustomUser.objects.create_user(
            email="pupil@example.com", password="pw",
            first_name="Pu", last_name="Pil", gender="M", user_type=3,
        )
        student = student_user.student
        student.course = course
        student.session = session
        student.save()

        subject = Subject.objects.create(name="Mechanics", staff=staff, course=course)
        attendance = Attendance.objects.create(
            session=session, subject=subject, date=datetime.date(2024, 6, 1)
        )
        report = AttendanceReport.objects.create(
            student=student, attendance=attendance, status=True
        )

        self.assertTrue(report.status)
        self.assertEqual(report.attendance.subject.name, "Mechanics")
        self.assertEqual(report.student.course, course)


class StaffRatingTests(TestCase):
    """Students picking a favourite staff member and rating staff."""

    def setUp(self):
        self.course = Course.objects.create(name="Chemistry")

        staff_user = CustomUser.objects.create_user(
            email="ratedteacher@example.com", password="pw",
            first_name="Rita", last_name="Teach", gender="F", user_type=2,
        )
        self.staff = staff_user.staff
        self.staff.course = self.course
        self.staff.save()

        self.student_user = CustomUser.objects.create_user(
            email="ratingstudent@example.com", password="pw",
            first_name="Sam", last_name="Pupil", gender="M", user_type=3,
        )
        self.student = self.student_user.student
        self.student.course = self.course
        self.student.save()

    def test_create_rating(self):
        rating = StaffRating.objects.create(
            student=self.student, staff=self.staff, rating=4, comment="Clear lectures."
        )
        self.assertEqual(rating.rating, 4)
        self.assertEqual(rating.staff, self.staff)
        self.assertEqual(str(rating), "Pupil, Sam rated Teach Rita : 4")

    def test_rating_unique_per_student_staff(self):
        StaffRating.objects.create(student=self.student, staff=self.staff, rating=3)
        # A second rating for the same (student, staff) pair must be rejected.
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                StaffRating.objects.create(student=self.student, staff=self.staff, rating=5)

    def test_favourite_staff_persists(self):
        self.student.favourite_staff = self.staff
        self.student.save()
        refreshed = Student.objects.get(pk=self.student.pk)
        self.assertEqual(refreshed.favourite_staff, self.staff)

    def test_favourite_staff_set_null_on_staff_delete(self):
        self.student.favourite_staff = self.staff
        self.student.save()
        # Deleting the staff's user cascades to Staff; favourite_staff should null out,
        # not cascade-delete the student.
        self.staff.admin.delete()
        refreshed = Student.objects.get(pk=self.student.pk)
        self.assertIsNone(refreshed.favourite_staff)

    def test_rate_staff_view_saves_rating_and_favourite(self):
        client = Client()
        client.force_login(self.student_user)
        response = client.post(
            reverse("student_rate_staff"),
            {
                "rating_{}".format(self.staff.id): "5",
                "comment_{}".format(self.staff.id): "Excellent mentor.",
                "favourite": str(self.staff.id),
            },
        )
        # View redirects back on success.
        self.assertEqual(response.status_code, 302)

        rating = StaffRating.objects.get(student=self.student, staff=self.staff)
        self.assertEqual(rating.rating, 5)
        self.assertEqual(rating.comment, "Excellent mentor.")

        self.student.refresh_from_db()
        self.assertEqual(self.student.favourite_staff, self.staff)


class PasswordStandardTests(TestCase):
    """Passwords must be >= 8 chars and contain a special character."""

    def test_too_short_rejected(self):
        with self.assertRaises(ValidationError):
            validate_password_strength("Ab1!")

    def test_no_special_char_rejected(self):
        with self.assertRaises(ValidationError):
            validate_password_strength("abcdefgh")

    def test_valid_password_accepted(self):
        # Should not raise.
        self.assertEqual(validate_password_strength("Valid123!"), "Valid123!")


class LoginCaptchaTests(TestCase):
    """The arithmetic captcha must gate the login form.

    The answer is seeded directly into the session (the same place
    login_page stores it) rather than GET-ing the login template — that
    keeps these tests focused on the gate logic and avoids the test
    client's template-context copy, which is brittle on some Python builds.
    """

    def setUp(self):
        self.user = CustomUser.objects.create_user(
            email="captchaadmin@example.com", password="Admin123!",
            first_name="Cap", last_name="Admin", gender="M", user_type=1,
        )

    def _seed_captcha(self, client, answer):
        session = client.session
        session["captcha_answer"] = answer
        session.save()

    def test_correct_captcha_logs_in(self):
        client = Client()
        self._seed_captcha(client, 7)
        response = client.post(reverse("user_login"), {
            "email": "captchaadmin@example.com",
            "password": "Admin123!",
            "captcha": "7",
        })
        self.assertEqual(response.status_code, 302)
        self.assertIn("_auth_user_id", client.session)

    def test_wrong_captcha_blocks_login(self):
        client = Client()
        self._seed_captcha(client, 7)
        response = client.post(reverse("user_login"), {
            "email": "captchaadmin@example.com",
            "password": "Admin123!",
            "captcha": "8",
        })
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("_auth_user_id", client.session)

    def test_missing_captcha_blocks_login(self):
        client = Client()
        self._seed_captcha(client, 7)
        client.post(reverse("user_login"), {
            "email": "captchaadmin@example.com",
            "password": "Admin123!",
        })
        self.assertNotIn("_auth_user_id", client.session)

    def test_captcha_is_single_use(self):
        # A correct captcha must not be replayable for a second login.
        client = Client()
        self._seed_captcha(client, 7)
        client.post(reverse("user_login"), {
            "email": "captchaadmin@example.com", "password": "Admin123!", "captcha": "7",
        })
        client.logout()
        response = client.post(reverse("user_login"), {
            "email": "captchaadmin@example.com", "password": "Admin123!", "captcha": "7",
        })
        self.assertNotIn("_auth_user_id", client.session)
