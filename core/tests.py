import sys
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
import datetime
from unittest.mock import patch

from core.models import (
    User, Course, Batch, Subject, TeacherAssignment,
    StudentProfile, LiveClass, Assignment, AssignmentSubmission,
    Exam, ExamQuestion, ExamSubmission, ExamAnswer, TeacherReview, Attendance,
    RecordedVideo, get_student_ranking_metrics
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
            last_name='Oak',
            phone='1234567890'
        )

        # 3. Academic setup
        self.course = Course.objects.create(name='Physics Course')
        self.batch = Batch.objects.create(name='A')
        self.subject = Subject.objects.create(name='Mathematics')

        self.ta = TeacherAssignment.objects.create(
            teacher=self.teacher,
            course=self.course,
            batch=self.batch,
            subject=self.subject
        )

    def test_01_user_registration_and_admin_approval(self):
        # Register student
        res_stud = self.client.post(reverse('register'), {
            'role': 'STUDENT',
            'name': 'Alice Student',
            'email': 'alice@student.com',
            'phone': '0987654321',
            'password': 'password123',
            'confirm_password': 'password123',
            'course_id': self.course.id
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

        # Admin approves Alice with a batch
        self.client.login(username='admin_user', password='adminpassword')
        approve_res = self.client.post(reverse('admin_users'), {
            'action': 'approve',
            'user_id': alice.id,
            'batch_id': self.batch.id
        })
        alice.refresh_from_db()
        self.assertTrue(alice.is_approved)
        
        # Verify student profile gets course and batch assigned
        sp = alice.student_profile
        self.assertEqual(sp.course, self.course)
        self.assertEqual(sp.batch, self.batch)

        print("[✓] Test 01: User registration and admin approval workflow verified.")

    def test_02_role_based_access_control(self):
        # Student user
        student_user = User.objects.create_user(
            username='student_bob',
            email='bob@student.com',
            password='password123',
            role=User.Role.STUDENT,
            is_approved=True,
            phone='5556667777'
        )
        sp = StudentProfile.objects.create(user=student_user, course=self.course, batch=self.batch)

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
            is_approved=True,
            phone='4445556666'
        )
        sp = StudentProfile.objects.create(user=student_user, course=self.course, batch=self.batch)

        # Create Daily Quick Test with 2 questions
        exam = Exam.objects.create(
            title='Algebra Quiz 1',
            exam_type=Exam.ExamType.DAILY_QUICK,
            course=self.course,
            batch=self.batch,
            subject=self.subject,
            teacher=self.teacher,
            total_marks=20,
            scheduled_at=timezone.now() + timezone.timedelta(hours=1)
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
            is_approved=True,
            phone='3334445555'
        )
        sp = StudentProfile.objects.create(user=student_user, course=self.course, batch=self.batch)

        # Monthly Recap Exam
        exam = Exam.objects.create(
            title='Monthly Math Recap',
            exam_type=Exam.ExamType.MONTHLY_RECAP,
            course=self.course,
            batch=self.batch,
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

    def test_05_recorded_videos_attendance_and_ranking(self):
        # Admin creates video directly bound to a course
        s_user = User.objects.create_user(
            username='eve_student',
            email='eve@student.com',
            password='password123',
            role=User.Role.STUDENT,
            is_approved=True,
            phone='2223334444'
        )
        sp = StudentProfile.objects.create(user=s_user, course=self.course, batch=self.batch)

        self.client.login(username='admin_user', password='adminpassword')
        pl_res = self.client.post(reverse('admin_recorded_classes'), {
            'action': 'create_video',
            'course_id': self.course.id,
            'subject_id': self.subject.id,
            'title': 'Physics Lecture 1',
            'description': 'Intro to Mechanics',
            'youtube_url': 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'
        })
        
        # Verify video creation and subject assignment
        video = RecordedVideo.objects.filter(course=self.course, title='Physics Lecture 1').first()
        self.assertIsNotNone(video)
        self.assertEqual(video.subject, self.subject)

        # Teacher creates attendance sheet
        lc = LiveClass.objects.create(
            title='Physics Live Lab',
            meeting_link='https://meet.google.com/xyz-123',
            scheduled_at=timezone.now(),
            course=self.course,
            batch=self.batch,
            teacher=self.teacher,
            status=LiveClass.Status.COMPLETED
        )
        self.client.login(username='teacher_user', password='teacherpassword')
        att_res = self.client.post(reverse('teacher_attendance_sheet'), {
            'course_id': self.course.id,
            'batch_id': self.batch.id,
            'live_class_id': lc.id,
            'date': timezone.now().strftime('%Y-%m-%d'),
            f'student_{sp.id}': 'PRESENT'
        })
        self.assertTrue(Attendance.objects.filter(student=sp, status=Attendance.Status.PRESENT).exists())

        # Verify Student Ranking metrics calculation
        metrics = get_student_ranking_metrics(sp)
        self.assertEqual(metrics['rank'], 1)
        self.assertEqual(metrics['attendance_perc'], 100.0)

        # Create a second live class for the same course and batch
        lc2 = LiveClass.objects.create(
            title='Physics Live Lab 2',
            meeting_link='https://meet.google.com/xyz-456',
            scheduled_at=timezone.now() + timezone.timedelta(days=1),
            course=self.course,
            batch=self.batch,
            teacher=self.teacher,
            status=LiveClass.Status.COMPLETED
        )
        # Mark student absent for this second class
        Attendance.objects.create(
            student=sp,
            live_class=lc2,
            status=Attendance.Status.ABSENT,
            course=self.course,
            batch=self.batch,
            date=(timezone.now() + timezone.timedelta(days=1)).date()
        )

        metrics2 = get_student_ranking_metrics(sp)
        self.assertEqual(metrics2['attendance_perc'], 50.0)

        print("[✓] Test 05: Recorded Videos, Live Attendance Sheet, and Student Ranking verified.")

    def test_06_student_subpages_routing(self):
        # Register and approve a student
        s_user = User.objects.create_user(
            username='subpage_student',
            email='sub@student.com',
            password='password123',
            role=User.Role.STUDENT,
            is_approved=True,
            phone='4445556666'
        )
        sp = StudentProfile.objects.create(user=s_user, course=self.course, batch=self.batch)

        self.client.login(username='subpage_student', password='password123')

        # Test Dashboard (HTTP 200)
        res_dash = self.client.get(reverse('student_dashboard'))
        self.assertEqual(res_dash.status_code, 200)

        # Test Live Classes Page (HTTP 200)
        res_live = self.client.get(reverse('student_live_classes'))
        self.assertEqual(res_live.status_code, 200)

        # Test Recorded Classes Page (HTTP 200)
        res_recorded = self.client.get(reverse('student_recorded_classes'))
        self.assertEqual(res_recorded.status_code, 200)

        # Test Assignments Page (HTTP 200)
        res_asgn = self.client.get(reverse('student_assignments'))
        self.assertEqual(res_asgn.status_code, 200)

        # Test Exams Page (HTTP 200)
        res_exams = self.client.get(reverse('student_exams'))
        self.assertEqual(res_exams.status_code, 200)

        print("[✓] Test 06: Student dashboard sub-page routing and rendering verified.")

    def test_07_admin_edit_and_search_users(self):
        # Log in as admin
        self.client.login(username='admin_user', password='adminpassword')

        # 1. Test Search by email
        res_search_email = self.client.get(reverse('admin_users') + '?q=teacher@school.com')
        self.assertEqual(res_search_email.status_code, 200)
        self.assertContains(res_search_email, 'teacher@school.com')
        self.assertNotContains(res_search_email, 'student@school.com')

        # 2. Test Search by phone
        res_search_phone = self.client.get(reverse('admin_users') + '?q=1234567890')
        self.assertEqual(res_search_phone.status_code, 200)
        self.assertContains(res_search_phone, '1234567890')

        # 3. Test Edit User action
        t_user = User.objects.get(username='teacher_user')
        res_edit = self.client.post(reverse('admin_users'), {
            'action': 'edit_user',
            'user_id': t_user.id,
            'name': 'Updated Teacher Name',
            'username': 'teacher_user_updated',
            'email': 'teacher_updated@school.com',
            'phone': '9998887777',
            'role': 'TEACHER',
            'is_approved': 'true'
        })
        self.assertEqual(res_edit.status_code, 302) # Redirects back

        # Verify database fields updated
        t_user.refresh_from_db()
        self.assertEqual(t_user.first_name, 'Updated')
        self.assertEqual(t_user.last_name, 'Teacher Name')
        self.assertEqual(t_user.username, 'teacher_user_updated')
        self.assertEqual(t_user.email, 'teacher_updated@school.com')
        self.assertEqual(t_user.phone, '9998887777')

        print("[✓] Test 07: Admin edit user information and search by email/phone verified.")

    def test_08_youtube_secure_player_flow(self):
        # Log in a student bob
        student_user = User.objects.create_user(
            username='student_bob_yt',
            email='bob_yt@student.com',
            password='password123',
            role=User.Role.STUDENT,
            is_approved=True,
            phone='5556667777'
        )
        StudentProfile.objects.create(user=student_user, course=self.course, batch=self.batch)
        self.client.login(username='student_bob_yt', password='password123')

        # Create a recorded video
        video = RecordedVideo.objects.create(
            course=self.course,
            title='Physics Video Lecture',
            youtube_url='https://www.youtube.com/watch?v=dQw4w9WgXcQ'
        )

        # Call Watch Start
        res_start = self.client.post(reverse('recorded_video_watch_start', kwargs={'video_id': video.id}))
        self.assertEqual(res_start.status_code, 200)
        data = res_start.json()
        self.assertTrue(data['success'])
        self.assertEqual(data['youtube_id'], 'dQw4w9WgXcQ')
        self.assertIn('https://www.youtube.com/embed/dQw4w9WgXcQ', data['embed_url'])

        # Call Heartbeat (which is now a simple success endpoint)
        res_hb = self.client.post(reverse('recorded_video_watch_heartbeat', kwargs={'video_id': video.id}))
        self.assertEqual(res_hb.status_code, 200)
        self.assertTrue(res_hb.json()['success'])

        # Call Watch Close (which is now a simple success endpoint)
        res_close = self.client.post(reverse('recorded_video_watch_close', kwargs={'video_id': video.id}))
        self.assertEqual(res_close.status_code, 200)
        self.assertTrue(res_close.json()['success'])

        print("[✓] Test 08: YouTube secure player flow, start, heartbeat, and close verified.")

    def test_09_new_enhancements(self):
        # 1. Test Multiple-subject Teacher Assignments
        self.client.login(username='admin_user', password='adminpassword')
        subject2 = Subject.objects.create(name='Chemistry')
        res = self.client.post(reverse('admin_academics'), {
            'action': 'assign_teacher',
            'teacher_id': self.teacher.id,
            'course_id': self.course.id,
            'batch_id': self.batch.id,
            'subject_ids': [self.subject.id, subject2.id]
        })
        self.assertEqual(res.status_code, 302)
        # Check assignments exist
        self.assertTrue(TeacherAssignment.objects.filter(teacher=self.teacher, course=self.course, batch=self.batch, subject=self.subject).exists())
        self.assertTrue(TeacherAssignment.objects.filter(teacher=self.teacher, course=self.course, batch=self.batch, subject=subject2).exists())

        # 2. Test Video Upload to Multiple Courses
        course2 = Course.objects.create(name='Chemistry Course')
        res_vid = self.client.post(reverse('admin_recorded_classes'), {
            'action': 'create_video',
            'course_ids': [self.course.id, course2.id],
            'subject_id': self.subject.id,
            'title': 'Dual Lecture Video',
            'youtube_url': 'https://www.youtube.com/watch?v=dQw4w9WgXcQ'
        })
        self.assertEqual(res_vid.status_code, 302)
        # Verify both videos are created
        self.assertEqual(RecordedVideo.objects.filter(title='Dual Lecture Video').count(), 2)
        self.assertTrue(RecordedVideo.objects.filter(course=self.course, title='Dual Lecture Video').exists())
        self.assertTrue(RecordedVideo.objects.filter(course=course2, title='Dual Lecture Video').exists())

        # 3. Test AJAX view to get course videos
        res_ajax = self.client.get(reverse('admin_get_course_videos', kwargs={'course_id': self.course.id}))
        self.assertEqual(res_ajax.status_code, 200)
        data = res_ajax.json()
        self.assertTrue(data['success'])
        self.assertTrue(len(data['videos']) > 0)
        video_titles = [v['title'] for v in data['videos']]
        self.assertIn('Dual Lecture Video', video_titles)

        # 4. Test Weekly Recap Exam status flow (not auto-graded instantly)
        student_user = User.objects.create_user(
            username='student_weekly_flow',
            email='weekly_flow@student.com',
            password='password123',
            role=User.Role.STUDENT,
            is_approved=True,
            phone='1234567890'
        )
        sp = StudentProfile.objects.create(user=student_user, course=self.course, batch=self.batch)
        
        # Create a WEEKLY_QUIZ exam (renamed to Weekly Recap Exam)
        exam = Exam.objects.create(
            title='Weekly Recap Test 1',
            exam_type=Exam.ExamType.WEEKLY_QUIZ,
            course=self.course,
            batch=self.batch,
            subject=self.subject,
            teacher=self.teacher,
            total_marks=20,
            scheduled_at=timezone.now() + datetime.timedelta(hours=1)
        )
        q1 = ExamQuestion.objects.create(
            exam=exam,
            question_text='MCQ question',
            question_type=ExamQuestion.QuestionType.RADIO,
            marks=10,
            options=['A', 'B', 'C', 'D'],
            correct_option=0
        )
        q2 = ExamQuestion.objects.create(
            exam=exam,
            question_text='Upload PDF answer',
            question_type=ExamQuestion.QuestionType.FILE,
            marks=10
        )

        self.client.login(username='student_weekly_flow', password='password123')
        # Submit the exam
        take_res = self.client.post(reverse('take_exam', kwargs={'exam_id': exam.id}), {
            f'question_{q1.id}': 0,
        })
        self.assertEqual(take_res.status_code, 302)
        
        submission = ExamSubmission.objects.get(exam=exam, student=sp)
        # Verify status is SUBMITTED and NOT EVALUATED (not auto-graded/published instantly)
        self.assertEqual(submission.status, ExamSubmission.Status.SUBMITTED)
        self.assertFalse(submission.is_published)

        print("[✓] Test 09: New enhancements (multiple-subject assignments, multi-course video upload, AJAX views, and Weekly Recap non-auto-grading flow) verified.")
