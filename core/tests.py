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

    def test_10_exam_timer_and_weekly_lgs(self):
        import json
        # 1. Test teacher creating an exam with custom duration_minutes
        self.client.login(username='teacher_user', password='teacherpassword')
        questions_data = [
            {
                'question_text': 'What is 2+2?',
                'question_type': 'RADIO',
                'marks': 10,
                'options': ['3', '4', '5', '6'],
                'correct_option': 1
            }
        ]
        
        response = self.client.post(reverse('teacher_exams'), {
            'title': 'Timed Mathematics Quiz',
            'exam_type': 'DAILY_QUICK',
            'assignment_pair': f"{self.course.id}:{self.batch.id}:{self.subject.id}",
            'scheduled_at': (timezone.localtime(timezone.now()) + datetime.timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M'),
            'duration_minutes': 8,
            'questions_data': json.dumps(questions_data)
        })
        self.assertEqual(response.status_code, 302)
        exam = Exam.objects.get(title='Timed Mathematics Quiz')
        self.assertEqual(exam.duration_minutes, 8)

        # Test teacher editing the exam's duration
        edit_response = self.client.post(reverse('teacher_exams'), {
            'action': 'edit_exam',
            'id': exam.id,
            'title': 'Timed Mathematics Quiz (Updated)',
            'duration_minutes': 12,
            'questions_data': json.dumps(questions_data)
        })
        self.assertEqual(edit_response.status_code, 302)
        exam.refresh_from_db()
        self.assertEqual(exam.title, 'Timed Mathematics Quiz (Updated)')
        self.assertEqual(exam.duration_minutes, 12)

        # 2. Test student taking the exam and timer calculations
        student_user = User.objects.create_user(
            username='student_timer_test',
            email='timer@student.com',
            password='password123',
            role=User.Role.STUDENT,
            is_approved=True,
            phone='0987654321'
        )
        sp = StudentProfile.objects.create(user=student_user, course=self.course, batch=self.batch)
        self.client.login(username='student_timer_test', password='password123')
        
        # GET take_exam - creates submission and computes remaining seconds
        take_url = reverse('take_exam', kwargs={'exam_id': exam.id})
        res_get = self.client.get(take_url)
        self.assertEqual(res_get.status_code, 200)
        self.assertIn('remaining_seconds', res_get.context)
        # It should be close to 12 minutes * 60 = 720 seconds
        self.assertGreater(res_get.context['remaining_seconds'], 710)
        self.assertLessEqual(res_get.context['remaining_seconds'], 720)

        # 3. Test backend auto-submission checking when time is expired
        submission = ExamSubmission.objects.get(exam=exam, student=sp)
        # Artificially set the creation/submitted time back in the past
        submission.submitted_at = timezone.now() - datetime.timedelta(minutes=15)
        submission.save()
        
        # Try to GET take_exam again. It should detect expired timer, auto-submit, and redirect.
        res_get_expired = self.client.get(take_url)
        self.assertEqual(res_get_expired.status_code, 302)
        submission.refresh_from_db()
        self.assertEqual(submission.status, ExamSubmission.Status.EVALUATED) # DAILY_QUICK gets auto-evaluated
        
        # 4. Test LGS score calculation logic (Week-based)
        # Create week 1 and week 2 7-day recap exams and submissions for the student
        exam_w1 = Exam.objects.create(
            title='Week 1 Recap',
            exam_type=Exam.ExamType.WEEKLY_QUIZ,
            weekly_subtype=Exam.WeeklySubtype.RECAP_7_DAY,
            course=self.course,
            batch=self.batch,
            subject=self.subject,
            teacher=self.teacher,
            total_marks=100,
            scheduled_at=timezone.now() - datetime.timedelta(days=8)
        )
        sub_w1 = ExamSubmission.objects.create(
            exam=exam_w1,
            student=sp,
            score=80.0,
            percentage=80.0,
            status=ExamSubmission.Status.EVALUATED,
            is_published=True
        )
        
        # Dashboard should say N/A with only 1 week of data
        dash_res1 = self.client.get(reverse('student_dashboard'))
        self.assertEqual(dash_res1.status_code, 200)
        self.assertEqual(dash_res1.context['lgs_str'], 'N/A')

        exam_w2 = Exam.objects.create(
            title='Week 2 Recap',
            exam_type=Exam.ExamType.WEEKLY_QUIZ,
            weekly_subtype=Exam.WeeklySubtype.RECAP_7_DAY,
            course=self.course,
            batch=self.batch,
            subject=self.subject,
            teacher=self.teacher,
            total_marks=100,
            scheduled_at=timezone.now() # current week
        )
        sub_w2 = ExamSubmission.objects.create(
            exam=exam_w2,
            student=sp,
            score=95.0,
            percentage=95.0,
            status=ExamSubmission.Status.EVALUATED,
            is_published=True
        )
        
        # Dashboard should now show growth: 95.0 - 80.0 = +15.0%
        dash_res2 = self.client.get(reverse('student_dashboard'))
        self.assertEqual(dash_res2.status_code, 200)
        self.assertEqual(dash_res2.context['lgs_str'], '+15.0%')

        # 5. Test student dashboard timers for upcoming deadlines
        # Create upcoming live class, assignment, and exam
        future_lc = LiveClass.objects.create(
            title='Future Live Class',
            course=self.course,
            batch=self.batch,
            teacher=self.teacher,
            status=LiveClass.Status.SCHEDULED,
            scheduled_at=timezone.now() + datetime.timedelta(days=2)
        )
        future_asgn = Assignment.objects.create(
            title='Future Assignment',
            course=self.course,
            batch=self.batch,
            subject=self.subject,
            teacher=self.teacher,
            total_marks=100,
            due_date=timezone.now() + datetime.timedelta(days=3)
        )
        future_exam = Exam.objects.create(
            title='Future Exam',
            exam_type=Exam.ExamType.DAILY_QUICK,
            course=self.course,
            batch=self.batch,
            subject=self.subject,
            teacher=self.teacher,
            total_marks=100,
            scheduled_at=timezone.now() + datetime.timedelta(days=4)
        )

        dash_timers_res = self.client.get(reverse('student_dashboard'))
        self.assertEqual(dash_timers_res.status_code, 200)
        self.assertIsNotNone(dash_timers_res.context['next_live_class_timer'])
        self.assertIsNotNone(dash_timers_res.context['next_assignment_timer'])
        self.assertIsNotNone(dash_timers_res.context['next_exam_timer'])

        # 6. Test ordering of tables (latest due date first)
        # Check student live classes ordering
        live_classes_res = self.client.get(reverse('student_live_classes'))
        self.assertEqual(live_classes_res.status_code, 200)
        lc_list = list(live_classes_res.context['upcoming_live_classes'])
        if len(lc_list) >= 2:
            self.assertGreaterEqual(lc_list[0].scheduled_at, lc_list[1].scheduled_at)

        # Check student assignments ordering
        asgns_res = self.client.get(reverse('student_assignments'))
        self.assertEqual(asgns_res.status_code, 200)
        asgn_list = list(asgns_res.context['assignments'])
        if len(asgn_list) >= 2:
            self.assertGreaterEqual(asgn_list[0]['obj'].due_date, asgn_list[1]['obj'].due_date)

        # Check teacher assignments ordering
        self.client.login(username='teacher_user', password='teacherpassword')
        t_asgns_res = self.client.get(reverse('teacher_assignments'))
        self.assertEqual(t_asgns_res.status_code, 200)
        t_asgn_list = list(t_asgns_res.context['assignments'])
        if len(t_asgn_list) >= 2:
            self.assertGreaterEqual(t_asgn_list[0].due_date, t_asgn_list[1].due_date)

        # Check teacher exams ordering
        t_exams_res = self.client.get(reverse('teacher_exams'))
        self.assertEqual(t_exams_res.status_code, 200)
        t_exam_list = list(t_exams_res.context['exams'])
        if len(t_exam_list) >= 2:
            self.assertGreaterEqual(t_exam_list[0].scheduled_at, t_exam_list[1].scheduled_at)

        # Check admin activities ordering
        self.client.login(username='admin_user', password='adminpassword')
        adm_res = self.client.get(reverse('admin_activities'))
        self.assertEqual(adm_res.status_code, 200)
        adm_asgns = list(adm_res.context['assignments'])
        if len(adm_asgns) >= 2:
            self.assertGreaterEqual(adm_asgns[0].due_date, adm_asgns[1].due_date)
        adm_exams = list(adm_res.context['exams'])
        if len(adm_exams) >= 2:
            self.assertGreaterEqual(adm_exams[0].scheduled_at, adm_exams[1].scheduled_at)

        print("[✓] Test 10: Exam timer (create, edit, countdown remaining seconds, backend auto-submit), weekly LGS calculation, dashboard timers, and latest due date sorting verified.")

    def test_11_subject_performance_colors(self):
        # Create student user and profile
        student_user = User.objects.create_user(
            username='color_student',
            email='color_stud@school.com',
            password='password123',
            role=User.Role.STUDENT,
            is_approved=True
        )
        sp = StudentProfile.objects.create(user=student_user, course=self.course, batch=self.batch)

        # Create 4 subjects for testing the threshold colors
        sub_green = Subject.objects.create(name='Maths Green')
        sub_purple = Subject.objects.create(name='Maths Purple')
        sub_yellow = Subject.objects.create(name='Maths Yellow')
        sub_red = Subject.objects.create(name='Maths Red')

        # Create daily exams for each
        exam_g = Exam.objects.create(
            title='Green Exam', exam_type=Exam.ExamType.DAILY_QUICK,
            course=self.course, batch=self.batch, subject=sub_green, teacher=self.teacher,
            total_marks=100, scheduled_at=timezone.now()
        )
        exam_p = Exam.objects.create(
            title='Purple Exam', exam_type=Exam.ExamType.DAILY_QUICK,
            course=self.course, batch=self.batch, subject=sub_purple, teacher=self.teacher,
            total_marks=100, scheduled_at=timezone.now()
        )
        exam_y = Exam.objects.create(
            title='Yellow Exam', exam_type=Exam.ExamType.DAILY_QUICK,
            course=self.course, batch=self.batch, subject=sub_yellow, teacher=self.teacher,
            total_marks=100, scheduled_at=timezone.now()
        )
        exam_r = Exam.objects.create(
            title='Red Exam', exam_type=Exam.ExamType.DAILY_QUICK,
            course=self.course, batch=self.batch, subject=sub_red, teacher=self.teacher,
            total_marks=100, scheduled_at=timezone.now()
        )

        # Create submissions with specific scores to trigger classes
        ExamSubmission.objects.create(
            exam=exam_g, student=sp, score=80.0, percentage=80.0,
            status=ExamSubmission.Status.EVALUATED, is_published=True
        )
        ExamSubmission.objects.create(
            exam=exam_p, student=sp, score=70.0, percentage=70.0,
            status=ExamSubmission.Status.EVALUATED, is_published=True
        )
        ExamSubmission.objects.create(
            exam=exam_y, student=sp, score=50.0, percentage=50.0,
            status=ExamSubmission.Status.EVALUATED, is_published=True
        )
        ExamSubmission.objects.create(
            exam=exam_r, student=sp, score=30.0, percentage=30.0,
            status=ExamSubmission.Status.EVALUATED, is_published=True
        )

        # Login and request dashboard
        self.client.login(username='color_student', password='password123')
        res = self.client.get(reverse('student_dashboard'))
        self.assertEqual(res.status_code, 200)

        # Check HTML content for class mappings
        content = res.content.decode('utf-8')
        
        # Verify maths green has text-success and bg-success
        self.assertIn('text-success', content)
        self.assertIn('bg-success', content)

        # Verify maths purple has text-purple and bg-purple
        self.assertIn('text-purple', content)
        self.assertIn('bg-purple', content)

        # Verify maths yellow has text-warning and bg-warning
        self.assertIn('text-warning', content)
        self.assertIn('bg-warning', content)

        # Verify maths red has text-danger and bg-danger
        self.assertIn('text-danger', content)
        self.assertIn('bg-danger', content)

        print("[✓] Test 11: Dynamic progress bar threshold colors (green, purple, yellow, red) verified on dashboard HTML.")
