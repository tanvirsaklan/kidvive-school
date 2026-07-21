import sys
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
import datetime

from core.models import (
    User, SchoolClass, Batch, ClassBatch, Subject, TeacherAssignment,
    StudentProfile, ParentProfile, LiveClass, Assignment, AssignmentSubmission,
    Exam, ExamQuestion, ExamSubmission, ExamAnswer, TeacherReview, Attendance,
    RecordedPlaylist, RecordedVideo, StudentRecordedPlaylist, get_student_ranking_metrics
)

class ComprehensiveSystemTest(TestCase):
    def setUp(self):
        self.client = Client()
        
        # 1. Admin setup
        self.admin = User.objects.create_superuser(
            username='admin_user',
            email='admin@school.com',
            password='adminpassword',
            role=User.Role.ADMIN
        )

        # 2. Teacher setup
        self.teacher = User.objects.create_user(
            username='teacher_user',
            email='teacher@school.com',
            password='teacherpassword',
            role=User.Role.TEACHER,
            first_name='Prof',
            last_name='Oak'
        )

        # 3. Academic setup
        self.s_class = SchoolClass.objects.create(name='Class 10')
        self.batch = Batch.objects.create(name='A')
        self.cb = ClassBatch.objects.create(school_class=self.s_class, batch=self.batch)
        self.subject = Subject.objects.create(name='Mathematics')

        self.ta = TeacherAssignment.objects.create(
            teacher=self.teacher,
            class_batch=self.cb,
            subject=self.subject
        )

    def test_01_user_registration_and_admin_approval(self):
        # Register student
        res_stud = self.client.post(reverse('register'), {
            'role': 'STUDENT',
            'name': 'Alice Student',
            'email': 'alice@student.com',
            'password': 'password123',
            'confirm_password': 'password123',
            'parent_email': 'bob@parent.com'
        })
        self.assertEqual(res_stud.status_code, 302)
        
        alice = User.objects.get(email='alice@student.com')
        self.assertFalse(alice.is_approved)

        # Attempt login before approval (should fail)
        login_res = self.client.post(reverse('login'), {
            'username': 'alice@student.com',
            'password': 'password123'
        })
        self.assertContains(login_res, 'pending admin approval')

        # Admin approves Alice
        self.client.login(username='admin_user', password='adminpassword')
        approve_res = self.client.post(reverse('admin_users'), {
            'action': 'approve',
            'user_id': alice.id
        })
        alice.refresh_from_db()
        self.assertTrue(alice.is_approved)

        print("[✓] Test 01: User registration and admin approval workflow verified.")

    def test_02_role_based_access_control(self):
        # Student user
        student_user = User.objects.create_user(
            username='student_bob',
            email='bob@student.com',
            password='password123',
            role=User.Role.STUDENT,
            is_approved=True
        )
        sp = StudentProfile.objects.create(user=student_user, class_batch=self.cb)

        # Student tries to access /admin -> should be redirected
        self.client.login(username='student_bob', password='password123')
        res_admin = self.client.get(reverse('admin_dashboard'))
        self.assertEqual(res_admin.status_code, 302)

        # Student accesses /student -> 200 OK
        res_stud = self.client.get(reverse('student_dashboard'))
        self.assertEqual(res_stud.status_code, 200)

        print("[✓] Test 02: Role-based access control and dashboard URL protection verified.")

    def test_03_mcq_daily_quick_test_auto_grading(self):
        # Create student profile
        student_user = User.objects.create_user(
            username='charlie',
            email='charlie@student.com',
            password='password123',
            role=User.Role.STUDENT,
            is_approved=True
        )
        sp = StudentProfile.objects.create(user=student_user, class_batch=self.cb)

        # Create Daily Quick Test with 2 questions
        exam = Exam.objects.create(
            title='Algebra Quiz 1',
            exam_type=Exam.ExamType.DAILY_QUICK,
            class_batch=self.cb,
            subject=self.subject,
            teacher=self.teacher,
            total_marks=20
        )
        q1 = ExamQuestion.objects.create(
            exam=exam,
            question_text='Solve 2x = 10',
            question_type=ExamQuestion.QuestionType.RADIO,
            marks=10,
            options=['x=2', 'x=5', 'x=10', 'x=0'],
            correct_option=1
        )
        q2 = ExamQuestion.objects.create(
            exam=exam,
            question_text='Solve x + 3 = 7',
            question_type=ExamQuestion.QuestionType.RADIO,
            marks=10,
            options=['x=1', 'x=2', 'x=4', 'x=5'],
            correct_option=2
        )

        # Student attempts exam (answers q1 correctly: index 1, q2 incorrectly: index 0)
        self.client.login(username='charlie', password='password123')
        res = self.client.post(reverse('take_exam', kwargs={'exam_id': exam.id}), {
            f'question_{q1.id}': 1,
            f'question_{q2.id}': 0,
        })

        sub = ExamSubmission.objects.get(exam=exam, student=sp)
        self.assertEqual(sub.score, 10.0)
        self.assertEqual(sub.percentage, 50.0)
        self.assertEqual(sub.status, ExamSubmission.Status.EVALUATED)
        self.assertTrue(sub.is_published)

        print("[✓] Test 03: MCQ Daily Quick Test auto-grading & percentage calculation verified.")

    def test_04_monthly_recap_grading_and_publish_lock(self):
        # Create student
        student_user = User.objects.create_user(
            username='david',
            email='david@student.com',
            password='password123',
            role=User.Role.STUDENT,
            is_approved=True
        )
        sp = StudentProfile.objects.create(user=student_user, class_batch=self.cb)

        # Monthly Recap Exam
        exam = Exam.objects.create(
            title='Monthly Math Recap',
            exam_type=Exam.ExamType.MONTHLY_RECAP,
            class_batch=self.cb,
            subject=self.subject,
            teacher=self.teacher,
            total_marks=50
        )
        q_file = ExamQuestion.objects.create(
            exam=exam,
            question_text='Upload solution for geometry problem',
            question_type=ExamQuestion.QuestionType.FILE,
            marks=50
        )

        sub = ExamSubmission.objects.create(
            exam=exam,
            student=sp,
            status=ExamSubmission.Status.SUBMITTED,
            is_published=False
        )
        ans = ExamAnswer.objects.create(exam_submission=sub, question=q_file)

        # Teacher grades submission and publishes
        self.client.login(username='teacher_user', password='teacherpassword')
        grade_res = self.client.post(reverse('teacher_grade_exam_submission', kwargs={'submission_id': sub.id}), {
            f'marks_{ans.id}': 45.0,
            'teacher_comments': 'Excellent proof!',
            'publish': 'true'
        })
        
        sub.refresh_from_db()
        self.assertTrue(sub.is_published)
        self.assertEqual(sub.score, 45.0)
        self.assertEqual(sub.percentage, 90.0)

        # Attempt to edit after publish lock (should fail)
        edit_res = self.client.post(reverse('teacher_grade_exam_submission', kwargs={'submission_id': sub.id}), {
            f'marks_{ans.id}': 10.0,
            'publish': 'true'
        })
        sub.refresh_from_db()
        self.assertEqual(sub.score, 45.0) # Unchanged due to publish lock

        print("[✓] Test 04: Monthly Recap evaluation, mark publishing, and lock protection verified.")

    def test_05_parent_multi_child_overview(self):
        # Create Parent and 2 Children
        p_user = User.objects.create_user(username='parent_dad', email='dad@family.com', password='password123', role=User.Role.PARENT, is_approved=True)
        parent_profile = ParentProfile.objects.create(user=p_user)

        s1_user = User.objects.create_user(username='child_one', email='c1@family.com', password='password123', role=User.Role.STUDENT, is_approved=True)
        s1 = StudentProfile.objects.create(user=s1_user, class_batch=self.cb)

        s2_user = User.objects.create_user(username='child_two', email='c2@family.com', password='password123', role=User.Role.STUDENT, is_approved=True)
        s2 = StudentProfile.objects.create(user=s2_user, class_batch=self.cb)

        parent_profile.children.add(s1, s2)

        # Parent views dashboard
        self.client.login(username='parent_dad', password='password123')
        res = self.client.get(reverse('parent_dashboard'))
        self.assertContains(res, 'child_one')
        self.assertContains(res, 'child_two')
        self.assertContains(res, 'Last 7-Days Attendance')

        print("[✓] Test 05: Parent multi-child view and attendance tracking verified.")

    def test_06_recorded_classes_attendance_and_ranking(self):
        # Admin creates playlist and assigns to student
        s_user = User.objects.create_user(username='eve_student', email='eve@student.com', password='password123', role=User.Role.STUDENT, is_approved=True)
        sp = StudentProfile.objects.create(user=s_user, class_batch=self.cb)

        self.client.login(username='admin_user', password='adminpassword')
        pl_res = self.client.post(reverse('admin_recorded_classes'), {
            'action': 'create_playlist',
            'title': 'Physics 101',
            'description': 'Intro to Mechanics'
        })
        pl = RecordedPlaylist.objects.get(title='Physics 101')

        # Admin assigns playlist to student
        assign_res = self.client.post(reverse('admin_recorded_classes'), {
            'action': 'assign_playlist_student',
            'student_id': sp.id,
            'playlist_id': pl.id
        })
        self.assertTrue(StudentRecordedPlaylist.objects.filter(student=sp, playlist=pl).exists())

        # Teacher creates attendance sheet
        lc = LiveClass.objects.create(
            title='Physics Live Lab',
            meeting_link='https://meet.google.com/xyz-123',
            scheduled_at=timezone.now(),
            class_batch=self.cb,
            teacher=self.teacher
        )
        self.client.login(username='teacher_user', password='teacherpassword')
        att_res = self.client.post(reverse('teacher_attendance_sheet'), {
            'class_batch_id': self.cb.id,
            'live_class_id': lc.id,
            'date': timezone.now().strftime('%Y-%m-%d'),
            f'student_{sp.id}': 'PRESENT'
        })
        self.assertTrue(Attendance.objects.filter(student=sp, status=Attendance.Status.PRESENT).exists())

        # Verify Student Ranking metrics calculation
        metrics = get_student_ranking_metrics(sp)
        self.assertEqual(metrics['rank'], 1)
        self.assertEqual(metrics['attendance_perc'], 100.0)

        print("[✓] Test 06: Recorded Classes, Live Attendance Sheet, and Student Ranking verified.")
