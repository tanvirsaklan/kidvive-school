"""
dummy_test_data.py

Populates db.sqlite3 with realistic dummy data for Kidvive School System:
- 1 Superuser / Admin
- 4 Courses (Class 9, Class 10, Class 11, Class 12)
- 3 Batches (Batch A, Batch B, Batch C) -> 12 Course+Batch Combinations
- 8 Subjects
- 10 Teachers with assigned subjects, courses, and batches
- 100 Students with varied performance profiles (Top, Good, Average, Weak-subject, Recovery)
- Multiple Live Classes (Completed, In-Progress, Scheduled with countdowns)
- Comprehensive Attendance Records
- Numerous Assignments & Submissions (Evaluated, Pending Evaluation, Overdue)
- Rich Exam Ecosystem:
  * Daily Quick Quizzes (MCQs)
  * Weekly Recap Exams (4-Day and 7-Day Recaps)
  * Monthly Recap Tests
  * Upcoming Exams with countdowns
- Exam Questions, Exam Submissions, and Exam Answers with realistic mark distributions
- Student Teacher Reviews
- Recorded Course Videos (YouTube)

Ensures all Dashboard views (Student, Teacher, Admin), Weekly/Monthly charts, LGS, LCS, SS,
Batch Rankings, and Weak Subjects cards demonstrate complete data across every combination.
"""

import os
import sys
import random
from datetime import timedelta

# Set up Django environment with DEBUG=True
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kidvive_school.settings')
os.environ['DEBUG'] = 'True'

import django
django.setup()

from django.utils import timezone
from django.db import transaction
from django.contrib.auth import get_user_model

from core.models import (
    User, Course, Batch, Subject, TeacherAssignment,
    StudentProfile, LiveClass, Attendance, Assignment,
    AssignmentSubmission, Exam, ExamQuestion, ExamSubmission,
    ExamAnswer, TeacherReview, RecordedVideo, get_student_ranking_metrics
)

print("=" * 70)
print("  KIDVIVE SCHOOL SYSTEM - DUMMY TEST DATA GENERATOR")
print("=" * 70)
print("Django Version:", django.__version__)
print("Database Engine:", django.conf.settings.DATABASES['default']['ENGINE'])
print("Database Name:", django.conf.settings.DATABASES['default']['NAME'])
print("=" * 70)

# Set random seed for reproducible yet realistic distribution
random.seed(42)

def generate_dummy_data():
    with transaction.atomic():
        now = timezone.now()
        current_year = now.year
        current_month = now.month

        print("\n[0/10] Resetting and cleaning existing dummy records...")
        Attendance.objects.all().delete()
        AssignmentSubmission.objects.all().delete()
        Assignment.objects.all().delete()
        ExamAnswer.objects.all().delete()
        ExamSubmission.objects.all().delete()
        ExamQuestion.objects.all().delete()
        Exam.objects.all().delete()
        LiveClass.objects.all().delete()
        TeacherReview.objects.all().delete()
        RecordedVideo.objects.all().delete()
        TeacherAssignment.objects.all().delete()
        StudentProfile.objects.all().delete()
        User.objects.filter(username__startswith='student_').delete()
        User.objects.filter(username__startswith='teacher_').delete()
        User.objects.filter(username='admin').delete()
        Course.objects.all().delete()
        Batch.objects.all().delete()
        Subject.objects.all().delete()
        print(" -> Existing test records cleared.")

        print("\n[1/10] Creating Admin / Superuser...")
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@kidvive.com',
                'first_name': 'System',
                'last_name': 'Administrator',
                'role': User.Role.ADMIN,
                'phone': '+8801700000000',
                'is_staff': True,
                'is_superuser': True,
                'is_approved': True
            }
        )
        admin_user.set_password('admin123')
        admin_user.save()
        print(f" -> Admin ready: username='admin', password='admin123', email='admin@kidvive.com'")

        print("\n[2/10] Creating Courses, Batches, and Subjects...")
        course_names = ["Class 9", "Class 10", "Class 11", "Class 12"]
        courses = [Course.objects.get_or_create(name=name)[0] for name in course_names]

        batch_names = ["Batch A", "Batch B", "Batch C"]
        batches = [Batch.objects.get_or_create(name=name)[0] for name in batch_names]

        subject_names = [
            "Mathematics",
            "Higher Mathematics",
            "Physics",
            "Chemistry",
            "Biology",
            "English",
            "ICT",
            "Bangla"
        ]
        subjects = [Subject.objects.get_or_create(name=name)[0] for name in subject_names]

        print(f" -> {len(courses)} Courses, {len(batches)} Batches, {len(subjects)} Subjects created.")

        print("\n[3/10] Creating 10 Teachers & Assigning Subjects/Courses/Batches...")
        teacher_data = [
            ("Dr. Rafiqul Islam", "Physics", "+8801711000001", "teacher1@kidvive.com", "teacher_rafiq"),
            ("Prof. Nusrat Jahan", "Chemistry", "+8801711000002", "teacher2@kidvive.com", "teacher_nusrat"),
            ("Dr. Tariqul Hasan", "Mathematics", "+8801711000003", "teacher3@kidvive.com", "teacher_tariq"),
            ("Farhana Ahmed", "Higher Mathematics", "+8801711000004", "teacher4@kidvive.com", "teacher_farhana"),
            ("Mahbubur Rahman", "Biology", "+8801711000005", "teacher5@kidvive.com", "teacher_mahbub"),
            ("Sabina Yasmin", "English", "+8801711000006", "teacher6@kidvive.com", "teacher_sabina"),
            ("Tanvir Ahmed", "ICT", "+8801711000007", "teacher7@kidvive.com", "teacher_tanvir"),
            ("Ayesha Siddiqua", "Bangla", "+8801711000008", "teacher8@kidvive.com", "teacher_ayesha"),
            ("Kamal Hossain", "Physics", "+8801711000009", "teacher9@kidvive.com", "teacher_kamal"),
            ("Shamsun Nahar", "Chemistry", "+8801711000010", "teacher10@kidvive.com", "teacher_shamsun"),
        ]

        teachers = []
        for full_name, primary_sub_name, phone, email, username in teacher_data:
            parts = full_name.split(' ')
            first_name = parts[0]
            last_name = " ".join(parts[1:])

            teacher, _ = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': email,
                    'first_name': first_name,
                    'last_name': last_name,
                    'role': User.Role.TEACHER,
                    'phone': phone,
                    'is_approved': True
                }
            )
            teacher.set_password('teacher123')
            teacher.save()
            teachers.append(teacher)

        # Distribute teacher assignments across all Course+Batch combinations
        assignments_count = 0
        for course in courses:
            for batch in batches:
                for subj_idx, subject in enumerate(subjects):
                    # Assign a designated teacher based on subject and index
                    t_idx = subj_idx % len(teachers)
                    teacher = teachers[t_idx]
                    TeacherAssignment.objects.get_or_create(
                        teacher=teacher,
                        course=course,
                        batch=batch,
                        subject=subject
                    )
                    assignments_count += 1
        print(f" -> 10 Teachers created (password='teacher123'). Total {assignments_count} Teacher Assignments established.")

        print("\n[4/10] Creating 100 Students with realistic profiles and performance tiers...")
        first_names = [
            "Sadia", "Tahmid", "Anika", "Zubair", "Fatima", "Nabil", "Mehnaz", "Shahriar",
            "Arif", "Tasnim", "Rakib", "Sultana", "Fahim", "Nusrat", "Imran", "Farzana",
            "Tanvir", "Samiya", "Asif", "Afsana", "Rafi", "Sumaiya", "Mahir", "Jannat",
            "Adnan", "Lamia", "Arman", "Humaira", "Rayhan", "Bushra", "Sakib", "Maliha"
        ]
        last_names = [
            "Rahman", "Islam", "Hasan", "Ahmed", "Chowdhury", "Khan", "Hossain", "Akter",
            "Kabir", "Alam", "Uddin", "Sarker", "Mahmud", "Karim", "Miah", "Bhuiyan"
        ]

        students = []
        student_profiles = []

        # 95 approved students distributed across courses & batches
        # 5 pending approval students (is_approved=False) for admin queue demo
        course_batch_pairs = [(c, b) for c in courses for b in batches]

        for i in range(1, 101):
            fn = random.choice(first_names)
            ln = random.choice(last_names)
            username = f"student_{i}"
            email = f"student{i}@kidvive.com"
            phone = f"+8801811{i:06d}"

            is_pending = (i > 95) # 5 pending students

            user, _ = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': email,
                    'first_name': fn,
                    'last_name': ln,
                    'role': User.Role.STUDENT,
                    'phone': phone,
                    'is_approved': not is_pending
                }
            )
            user.set_password('student123')
            user.save()
            students.append(user)

            if not is_pending:
                c, b = course_batch_pairs[(i - 1) % len(course_batch_pairs)]
            else:
                c = random.choice(courses)
                b = None # No batch yet assigned for pending

            profile, _ = StudentProfile.objects.get_or_create(
                user=user,
                defaults={
                    'course': c,
                    'batch': b
                }
            )
            profile.course = c
            profile.batch = b
            profile.save()
            student_profiles.append(profile)

        print(f" -> 100 Students created (password='student123'). 95 approved & assigned, 5 pending admin approval.")

        print("\n[5/10] Creating Recorded Course Videos (YouTube integration)...")
        sample_yt_videos = [
            ("Motion in 2D & Projectiles", "https://www.youtube.com/watch?v=dQw4w9WgXcQ", "Physics"),
            ("Newton's Laws and Free Body Diagrams", "https://www.youtube.com/watch?v=kJQP7kiw5Fk", "Physics"),
            ("Chemical Equilibrium & Le Chatelier Principle", "https://www.youtube.com/watch?v=3JZ_D3ELwOQ", "Chemistry"),
            ("Organic Nomenclature & Reaction Mechanisms", "https://www.youtube.com/watch?v=L_LUpnjgPso", "Chemistry"),
            ("Differential Calculus: Limits & Derivatives", "https://www.youtube.com/watch?v=9bZkp7q19f0", "Mathematics"),
            ("Integration Techniques & Definite Integrals", "https://www.youtube.com/watch?v=fJ9rUzIMcZQ", "Mathematics"),
            ("Vectors and 3D Geometry", "https://www.youtube.com/watch?v=k7RM-ot2NWY", "Higher Mathematics"),
            ("Cell Biology, Mitosis & Meiosis", "https://www.youtube.com/watch?v=8m6hHRlKwxY", "Biology"),
            ("Human Circulatory System & Cardiac Cycle", "https://www.youtube.com/watch?v=CevxZvSJLk8", "Biology"),
            ("English Grammar: Clauses & Modifiers", "https://www.youtube.com/watch?v=V-_O7nl0Ii0", "English"),
            ("HTML, CSS & Web Development Basics", "https://www.youtube.com/watch?v=kJQP7kiw5Fk", "ICT"),
            ("Bangla Grammar: Shondhi & Somash", "https://www.youtube.com/watch?v=3JZ_D3ELwOQ", "Bangla"),
        ]

        for course in courses:
            for title, url, subj_name in sample_yt_videos:
                sub = Subject.objects.filter(name=subj_name).first()
                RecordedVideo.objects.get_or_create(
                    course=course,
                    title=f"{course.name}: {title}",
                    defaults={
                        'subject': sub,
                        'description': f"Comprehensive video lecture on {title} for {course.name}.",
                        'youtube_url': url
                    }
                )
        print(f" -> {RecordedVideo.objects.count()} Recorded Video lectures created.")

        print("\n[6/10] Creating Live Classes & Attendance Records...")
        live_classes_created = 0
        attendance_created = 0

        # Create past completed classes (across last 4 weeks), 1 in-progress class today, and upcoming scheduled classes
        for course in courses:
            for batch in batches:
                assigned_teachers = TeacherAssignment.objects.filter(course=course, batch=batch)
                if not assigned_teachers.exists():
                    continue

                batch_students = StudentProfile.objects.filter(course=course, batch=batch)

                # 1. Past Completed Classes (Last 8 sessions over the past 30 days)
                for day_offset in [28, 24, 21, 17, 14, 10, 7, 3]:
                    class_time = now - timedelta(days=day_offset, hours=random.randint(1, 4))
                    ta = random.choice(assigned_teachers)
                    lc = LiveClass.objects.create(
                        title=f"{ta.subject.name} - Lecture {day_offset//3 + 1}",
                        description=f"Detailed review and discussion on {ta.subject.name}.",
                        meeting_link="https://meet.google.com/abc-defg-hij",
                        scheduled_at=class_time,
                        course=course,
                        batch=batch,
                        teacher=ta.teacher,
                        status=LiveClass.Status.COMPLETED
                    )
                    live_classes_created += 1

                    # Generate attendance records with realistic consistency
                    for idx, student in enumerate(batch_students):
                        # Student performance tiers affect attendance probability
                        tier = idx % 5
                        if tier in [0, 1]: # Top/Consistent
                            status = Attendance.Status.PRESENT if random.random() < 0.95 else Attendance.Status.ABSENT
                        elif tier in [2, 3]: # Average
                            status = Attendance.Status.PRESENT if random.random() < 0.80 else Attendance.Status.ABSENT
                        else: # Struggling
                            status = Attendance.Status.PRESENT if random.random() < 0.55 else Attendance.Status.ABSENT

                        Attendance.objects.create(
                            student=student,
                            date=class_time.date(),
                            status=status,
                            course=course,
                            batch=batch,
                            live_class=lc
                        )
                        attendance_created += 1

                # 2. In-Progress Class (Active today)
                ta = random.choice(assigned_teachers)
                LiveClass.objects.create(
                    title=f"{ta.subject.name} - Live Discussion (Active)",
                    description="Live interactive problem-solving session in progress.",
                    meeting_link="https://meet.google.com/live-now-demo",
                    scheduled_at=now - timedelta(minutes=15),
                    course=course,
                    batch=batch,
                    teacher=ta.teacher,
                    status=LiveClass.Status.IN_PROGRESS
                )
                live_classes_created += 1

                # 3. Scheduled Upcoming Classes (Next 1 to 4 days)
                for day_ahead in [1, 3]:
                    future_time = now + timedelta(days=day_ahead, hours=random.randint(2, 6))
                    ta = random.choice(assigned_teachers)
                    LiveClass.objects.create(
                        title=f"{ta.subject.name} - Upcoming Session {day_ahead}",
                        description="Upcoming regular curriculum lecture.",
                        meeting_link="https://meet.google.com/upcoming-session",
                        scheduled_at=future_time,
                        course=course,
                        batch=batch,
                        teacher=ta.teacher,
                        status=LiveClass.Status.SCHEDULED
                    )
                    live_classes_created += 1

        print(f" -> {live_classes_created} Live Classes & {attendance_created} Attendance entries created.")

        print("\n[7/10] Creating Assignments and Submissions (Evaluated, Pending, Overdue)...")
        assignments_created = 0
        asgn_subs_created = 0

        assignment_prompts = [
            ("Problem Set 1: Fundamental Concepts & Solved Proofs", 100),
            ("Problem Set 2: Numerical Problems & Applications", 100),
            ("Problem Set 3: Analytical Derivations & Diagrams", 50),
            ("Problem Set 4: Comprehensive Revision Assignment", 100),
            ("Problem Set 5: Advance Creative Questions", 100),
        ]

        for course in courses:
            for batch in batches:
                tas = TeacherAssignment.objects.filter(course=course, batch=batch)
                batch_students = list(StudentProfile.objects.filter(course=course, batch=batch))
                if not batch_students:
                    continue

                for ta in tas:
                    # Past assignments (evaluated & some pending evaluation for teacher dashboard)
                    for asgn_idx, (title_text, total_marks) in enumerate(assignment_prompts[:3]):
                        due_dt = now - timedelta(days=(20 - asgn_idx * 6))
                        created_dt = due_dt - timedelta(days=5)

                        asgn = Assignment.objects.create(
                            title=f"{ta.subject.name}: {title_text}",
                            question_text=f"Please submit complete handwritten solutions in PDF format for {ta.subject.name} chapter {asgn_idx+1}.",
                            course=course,
                            batch=batch,
                            subject=ta.subject,
                            teacher=ta.teacher,
                            total_marks=total_marks,
                            due_date=due_dt,
                        )
                        # Override auto_now_add for created_at
                        Assignment.objects.filter(id=asgn.id).update(created_at=created_dt)
                        assignments_created += 1

                        for s_idx, student in enumerate(batch_students):
                            tier = s_idx % 5
                            # Tier performance marks
                            if tier == 0:
                                marks = round(random.uniform(88, 98), 1)
                            elif tier == 1:
                                marks = round(random.uniform(78, 89), 1)
                            elif tier == 2:
                                marks = round(random.uniform(65, 79), 1)
                            elif tier == 3:
                                # Special case: weak in Physics or Higher Math
                                if ta.subject.name in ["Physics", "Higher Mathematics"]:
                                    marks = round(random.uniform(30, 48), 1)
                                else:
                                    marks = round(random.uniform(70, 85), 1)
                            else: # Struggling
                                marks = round(random.uniform(35, 58), 1)

                            # Scale to total_marks
                            marks = round(marks * (total_marks / 100.0), 1)

                            # Make most evaluated, but leave some as SUBMITTED (unevaluated) for recent assignment
                            if asgn_idx == 2 and s_idx in [0, 1]:
                                # Unevaluated submission for teacher dashboard demo
                                sub = AssignmentSubmission.objects.create(
                                    assignment=asgn,
                                    student=student,
                                    obtained_marks=None,
                                    teacher_comments="",
                                    status=AssignmentSubmission.Status.SUBMITTED,
                                    is_published=False
                                )
                            else:
                                sub = AssignmentSubmission.objects.create(
                                    assignment=asgn,
                                    student=student,
                                    obtained_marks=marks,
                                    teacher_comments="Well structured answers. Keep up the good work!" if marks >= 70 else "Needs improvement in derivations.",
                                    status=AssignmentSubmission.Status.EVALUATED,
                                    is_published=True
                                )
                            
                            sub_time = created_dt + timedelta(days=random.randint(1, 4))
                            AssignmentSubmission.objects.filter(id=sub.id).update(submitted_at=sub_time)
                            asgn_subs_created += 1

                    # 1 Future Open Assignment for countdown timer
                    future_asgn = Assignment.objects.create(
                        title=f"{ta.subject.name}: Mid-Term Project Assignment",
                        question_text="Submit complete project report and creative problem solutions before the deadline.",
                        course=course,
                        batch=batch,
                        subject=ta.subject,
                        teacher=ta.teacher,
                        total_marks=100,
                        due_date=now + timedelta(days=3, hours=5)
                    )
                    assignments_created += 1

        print(f" -> {assignments_created} Assignments & {asgn_subs_created} Assignment Submissions generated.")

        print("\n[8/10] Creating Comprehensive Exam Ecosystem (Daily, Weekly Recaps, Monthly Tests)...")
        exams_created = 0
        questions_created = 0
        exam_subs_created = 0
        answers_created = 0

        # Multiple question templates
        mcq_templates = [
            ("What is the SI unit of Force?", ["Pascal", "Newton", "Joule", "Watt"], 1),
            ("Which of the following is an inert gas?", ["Helium", "Oxygen", "Nitrogen", "Chlorine"], 0),
            ("What is the derivative of sin(x) with respect to x?", ["cos(x)", "-cos(x)", "tan(x)", "sec(x)"], 0),
            ("Which organelle is known as the powerhouse of the cell?", ["Ribosome", "Mitochondria", "Nucleus", "Golgi Body"], 1),
            ("What is the time complexity of Binary Search in a sorted array?", ["O(n)", "O(log n)", "O(n^2)", "O(1)"], 1),
            ("Which sentence is in the past perfect tense?", ["He has eaten.", "He had eaten.", "He is eating.", "He will eat."], 1),
            ("What is the value of log10(1000)?", ["1", "2", "3", "4"], 2),
            ("Which law describes the relationship between pressure and volume?", ["Boyle's Law", "Charles's Law", "Avogadro's Law", "Dalton's Law"], 0),
        ]

        for course in courses:
            for batch in batches:
                tas = list(TeacherAssignment.objects.filter(course=course, batch=batch))
                batch_students = list(StudentProfile.objects.filter(course=course, batch=batch))
                if not batch_students or not tas:
                    continue

                # 1. DAILY QUICK QUIZZES across current month & last month
                # Spread across different days of current month to produce a rich monthly performance graph!
                quiz_dates = [
                    now - timedelta(days=26),
                    now - timedelta(days=22),
                    now - timedelta(days=18),
                    now - timedelta(days=14),
                    now - timedelta(days=10),
                    now - timedelta(days=6),
                    now - timedelta(days=2),
                ]

                for q_idx, q_date in enumerate(quiz_dates):
                    ta = tas[q_idx % len(tas)]
                    exam = Exam.objects.create(
                        title=f"Daily Quick Quiz #{q_idx+1}: {ta.subject.name}",
                        exam_type=Exam.ExamType.DAILY_QUICK,
                        course=course,
                        batch=batch,
                        subject=ta.subject,
                        teacher=ta.teacher,
                        scheduled_at=q_date,
                        total_marks=30,
                        duration_minutes=10,
                    )
                    Exam.objects.filter(id=exam.id).update(created_at=q_date - timedelta(days=2))
                    exams_created += 1

                    # Add 3 MCQ questions
                    exam_questions = []
                    for k in range(3):
                        q_data = mcq_templates[(q_idx * 3 + k) % len(mcq_templates)]
                        eq = ExamQuestion.objects.create(
                            exam=exam,
                            question_text=q_data[0],
                            question_type=ExamQuestion.QuestionType.RADIO,
                            marks=10,
                            options=q_data[1],
                            correct_option=q_data[2]
                        )
                        exam_questions.append(eq)
                        questions_created += 1

                    # Generate student submissions
                    for s_idx, student in enumerate(batch_students):
                        tier = s_idx % 5
                        if tier == 0:
                            pct = random.uniform(85, 100)
                        elif tier == 1:
                            pct = random.uniform(75, 90)
                        elif tier == 2:
                            pct = random.uniform(60, 80)
                        elif tier == 3:
                            if ta.subject.name in ["Physics", "Higher Mathematics"]:
                                pct = random.uniform(30, 48)
                            else:
                                pct = random.uniform(70, 85)
                        else:
                            pct = random.uniform(35, 60)

                        score = round((pct / 100.0) * exam.total_marks, 1)
                        pct = round((score / exam.total_marks) * 100.0, 1)

                        sub = ExamSubmission.objects.create(
                            exam=exam,
                            student=student,
                            score=score,
                            percentage=pct,
                            teacher_comments="Good quiz performance." if pct >= 70 else "Review core concepts.",
                            status=ExamSubmission.Status.EVALUATED,
                            is_published=True,
                        )
                        ExamSubmission.objects.filter(id=sub.id).update(submitted_at=q_date + timedelta(minutes=5))
                        exam_subs_created += 1

                        # Create answers
                        for eq in exam_questions:
                            is_correct = random.random() < (pct / 100.0)
                            chosen = eq.correct_option if is_correct else ((eq.correct_option + 1) % 4)
                            obtained = eq.marks if is_correct else 0.0
                            ExamAnswer.objects.create(
                                exam_submission=sub,
                                question=eq,
                                selected_option=chosen,
                                obtained_marks=obtained
                            )
                            answers_created += 1

                # 2. WEEKLY RECAP EXAMS (4-Day and 7-Day Recaps) for LGS & SS formulas!
                # 3 consecutive weeks of 4-day and 7-day recap exams
                for week_idx in range(3, 0, -1):
                    base_week_date = now - timedelta(days=week_idx * 7)

                    for subtype, day_offset, subtype_label in [
                        (Exam.WeeklySubtype.RECAP_4_DAY, 4, "4-Day Recap"),
                        (Exam.WeeklySubtype.RECAP_7_DAY, 7, "7-Day Recap"),
                    ]:
                        sched_dt = base_week_date + timedelta(days=day_offset)
                        ta = tas[(week_idx + day_offset) % len(tas)]

                        w_exam = Exam.objects.create(
                            title=f"Week {4 - week_idx} {subtype_label} Quiz: {ta.subject.name}",
                            exam_type=Exam.ExamType.WEEKLY_QUIZ,
                            weekly_subtype=subtype,
                            course=course,
                            batch=batch,
                            subject=ta.subject,
                            teacher=ta.teacher,
                            scheduled_at=sched_dt,
                            total_marks=50,
                            duration_minutes=25,
                        )
                        Exam.objects.filter(id=w_exam.id).update(created_at=sched_dt - timedelta(days=3))
                        exams_created += 1

                        # 5 MCQ questions
                        w_questions = []
                        for k in range(5):
                            q_data = mcq_templates[(week_idx * 5 + k) % len(mcq_templates)]
                            eq = ExamQuestion.objects.create(
                                exam=w_exam,
                                question_text=f"[W{4-week_idx}] {q_data[0]}",
                                question_type=ExamQuestion.QuestionType.RADIO,
                                marks=10,
                                options=q_data[1],
                                correct_option=q_data[2]
                            )
                            w_questions.append(eq)
                            questions_created += 1

                        for s_idx, student in enumerate(batch_students):
                            tier = s_idx % 5
                            growth_bonus = (3 - week_idx) * 3.5 # Demonstrates positive LGS growth over weeks!
                            if tier == 0:
                                pct = min(100.0, random.uniform(85, 96) + growth_bonus)
                            elif tier == 1:
                                pct = min(100.0, random.uniform(76, 88) + growth_bonus)
                            elif tier == 2:
                                pct = min(100.0, random.uniform(62, 76) + growth_bonus)
                            elif tier == 3:
                                if ta.subject.name in ["Physics", "Higher Mathematics"]:
                                    pct = random.uniform(32, 47)
                                else:
                                    pct = min(100.0, random.uniform(72, 85) + growth_bonus)
                            else:
                                pct = random.uniform(38, 58)

                            score = round((pct / 100.0) * w_exam.total_marks, 1)
                            pct = round((score / w_exam.total_marks) * 100.0, 1)

                            w_sub = ExamSubmission.objects.create(
                                exam=w_exam,
                                student=student,
                                score=score,
                                percentage=pct,
                                teacher_comments="Solid performance in weekly review." if pct >= 75 else "Keep practicing.",
                                status=ExamSubmission.Status.EVALUATED,
                                is_published=True
                            )
                            ExamSubmission.objects.filter(id=w_sub.id).update(submitted_at=sched_dt + timedelta(minutes=15))
                            exam_subs_created += 1

                            for eq in w_questions:
                                is_correct = random.random() < (pct / 100.0)
                                chosen = eq.correct_option if is_correct else ((eq.correct_option + 1) % 4)
                                obtained = eq.marks if is_correct else 0.0
                                ExamAnswer.objects.create(
                                    exam_submission=w_sub,
                                    question=eq,
                                    selected_option=chosen,
                                    obtained_marks=obtained
                                )
                                answers_created += 1

                # 3. MONTHLY RECAP TESTS (Past Month and Current Month)
                for m_offset, m_label in [(32, "Last Month Recap Test"), (5, "Current Month Major Mock Test")]:
                    m_date = now - timedelta(days=m_offset)
                    ta = random.choice(tas)

                    m_exam = Exam.objects.create(
                        title=f"{m_label} - {ta.subject.name}",
                        exam_type=Exam.ExamType.MONTHLY_RECAP,
                        course=course,
                        batch=batch,
                        subject=ta.subject,
                        teacher=ta.teacher,
                        scheduled_at=m_date,
                        total_marks=100,
                        duration_minutes=60,
                    )
                    Exam.objects.filter(id=m_exam.id).update(created_at=m_date - timedelta(days=5))
                    exams_created += 1

                    # File upload / written question
                    eq = ExamQuestion.objects.create(
                        exam=m_exam,
                        question_text=f"Monthly Comprehensive Examination Paper for {ta.subject.name}. Solve all questions in the attached sheet and upload solution PDF.",
                        question_type=ExamQuestion.QuestionType.FILE,
                        marks=100,
                        options=[]
                    )
                    questions_created += 1

                    for s_idx, student in enumerate(batch_students):
                        tier = s_idx % 5
                        if tier == 0:
                            pct = random.uniform(88, 98)
                        elif tier == 1:
                            pct = random.uniform(78, 89)
                        elif tier == 2:
                            pct = random.uniform(65, 78)
                        elif tier == 3:
                            if ta.subject.name in ["Physics", "Higher Mathematics"]:
                                pct = random.uniform(34, 48)
                            else:
                                pct = random.uniform(74, 86)
                        else:
                            pct = random.uniform(40, 58)

                        score = round((pct / 100.0) * m_exam.total_marks, 1)
                        pct = round((score / m_exam.total_marks) * 100.0, 1)

                        # Leave 1 or 2 monthly test submissions as SUBMITTED (unevaluated) for teacher dashboard
                        if m_offset == 5 and s_idx in [0, 1]:
                            m_sub = ExamSubmission.objects.create(
                                exam=m_exam,
                                student=student,
                                score=0.0,
                                percentage=0.0,
                                teacher_comments="",
                                status=ExamSubmission.Status.SUBMITTED,
                                is_published=False
                            )
                        else:
                            m_sub = ExamSubmission.objects.create(
                                exam=m_exam,
                                student=student,
                                score=score,
                                percentage=pct,
                                teacher_comments="Excellent analytical answers!" if pct >= 80 else "Need more thorough derivations.",
                                status=ExamSubmission.Status.EVALUATED,
                                is_published=True
                            )

                        ExamSubmission.objects.filter(id=m_sub.id).update(submitted_at=m_date + timedelta(minutes=45))
                        exam_subs_created += 1

                        ExamAnswer.objects.create(
                            exam_submission=m_sub,
                            question=eq,
                            obtained_marks=score if m_sub.status == ExamSubmission.Status.EVALUATED else 0.0
                        )
                        answers_created += 1

                # 4. UPCOMING EXAM for countdown timer
                future_ta = random.choice(tas)
                Exam.objects.create(
                    title=f"Upcoming Term Exam: {future_ta.subject.name}",
                    exam_type=Exam.ExamType.DAILY_QUICK,
                    course=course,
                    batch=batch,
                    subject=future_ta.subject,
                    teacher=future_ta.teacher,
                    scheduled_at=now + timedelta(days=2, hours=3),
                    total_marks=50,
                    duration_minutes=30
                )
                exams_created += 1

        print(f" -> {exams_created} Exams, {questions_created} Questions, {exam_subs_created} Exam Submissions, {answers_created} Exam Answers generated.")

        print("\n[9/10] Creating Student Teacher Reviews & Ratings...")
        review_comments = [
            "Outstanding teaching methodology! Explains complex concepts with great clarity.",
            "Very patient and always clarifies doubts during and after live classes.",
            "Makes mathematics extremely intuitive and easy to grasp.",
            "Great interactive lectures with real-life examples and practical problem solving.",
            "Provides detailed feedback on assignments which helps improve marks.",
            "Very organized class presentations and wonderful encouragement.",
        ]

        reviews_created = 0
        for student in student_profiles[:60]:
            if not student.course or not student.batch:
                continue
            assigned_teachers = list(TeacherAssignment.objects.filter(course=student.course, batch=student.batch))
            if not assigned_teachers:
                continue
            
            # Review 1-2 teachers
            for ta in random.sample(assigned_teachers, min(2, len(assigned_teachers))):
                TeacherReview.objects.get_or_create(
                    student=student,
                    teacher=ta.teacher,
                    defaults={
                        'rating': random.choice([4, 5, 5, 4, 3, 5]),
                        'feedback_text': random.choice(review_comments)
                    }
                )
                reviews_created += 1

        print(f" -> {reviews_created} Teacher Reviews recorded.")

        print("\n[10/10] Verifying System Integrations & Metrics...")
        # Verify ranking calculation on sample student
        sample_student = student_profiles[0]
        metrics = get_student_ranking_metrics(sample_student)
        print(f" -> Sample Student: {sample_student.user.get_full_name()} ({sample_student.course.name} - {sample_student.batch.name})")
        print(f"    * Rank: #{metrics['rank']} of {metrics['total_students']}")
        print(f"    * Success Score (SS): {metrics['overall_score']}%")
        print(f"    * Academic Average: {metrics['academic_avg']}%")
        print(f"    * Attendance Consistency: {metrics['attendance_perc']}%")

        print("\n" + "=" * 70)
        print("  DUMMY DATA GENERATION COMPLETED SUCCESSFULLY!")
        print("=" * 70)
        print("Summary of Generated Records:")
        print(f"  - Users Total:            {User.objects.count()} (1 Admin, {User.objects.filter(role=User.Role.TEACHER).count()} Teachers, {User.objects.filter(role=User.Role.STUDENT).count()} Students)")
        print(f"  - Courses:                {Course.objects.count()}")
        print(f"  - Batches:                {Batch.objects.count()}")
        print(f"  - Subjects:               {Subject.objects.count()}")
        print(f"  - Teacher Assignments:    {TeacherAssignment.objects.count()}")
        print(f"  - Student Profiles:       {StudentProfile.objects.count()}")
        print(f"  - Live Classes:           {LiveClass.objects.count()} ({LiveClass.objects.filter(status=LiveClass.Status.COMPLETED).count()} Completed, {LiveClass.objects.filter(status=LiveClass.Status.IN_PROGRESS).count()} In-Progress, {LiveClass.objects.filter(status=LiveClass.Status.SCHEDULED).count()} Scheduled)")
        print(f"  - Attendance Records:     {Attendance.objects.count()}")
        print(f"  - Assignments:            {Assignment.objects.count()}")
        print(f"  - Assignment Submissions: {AssignmentSubmission.objects.count()} ({AssignmentSubmission.objects.filter(status=AssignmentSubmission.Status.EVALUATED).count()} Evaluated, {AssignmentSubmission.objects.filter(status=AssignmentSubmission.Status.SUBMITTED).count()} Pending Evaluation)")
        print(f"  - Exams:                  {Exam.objects.count()}")
        print(f"  - Exam Questions:         {ExamQuestion.objects.count()}")
        print(f"  - Exam Submissions:       {ExamSubmission.objects.count()} ({ExamSubmission.objects.filter(status=ExamSubmission.Status.EVALUATED).count()} Evaluated, {ExamSubmission.objects.filter(status=ExamSubmission.Status.SUBMITTED).count()} Pending Evaluation)")
        print(f"  - Exam Answers:           {ExamAnswer.objects.count()}")
        print(f"  - Teacher Reviews:        {TeacherReview.objects.count()}")
        print(f"  - Recorded Videos:        {RecordedVideo.objects.count()}")
        print("=" * 70)
        print("Login Credentials:")
        print("  * Admin:   admin / admin123 (or email: admin@kidvive.com)")
        print("  * Teachers: teacher_rafiq, teacher_nusrat, teacher_tariq, ... / teacher123 (or email: teacher1@kidvive.com ...)")
        print("  * Students: student_1, student_2, student_3, ... / student123 (or email: student1@kidvive.com ...)")
        print("=" * 70)


if __name__ == '__main__':
    generate_dummy_data()
