from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from django.db.models import Avg, Sum
from django.core.exceptions import ValidationError
import re

class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'Admin'
        TEACHER = 'TEACHER', 'Teacher'
        STUDENT = 'STUDENT', 'Student'

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT)
    phone = models.CharField(max_length=20, blank=True, null=True)
    is_approved = models.BooleanField(default=False)

    def clean(self):
        super().clean()
        if self.role in [self.Role.STUDENT, self.Role.TEACHER]:
            if not self.email:
                raise ValidationError({'email': "Email is mandatory for students and teachers."})
            if not self.phone:
                raise ValidationError({'phone': "Phone number is mandatory for students and teachers."})

    def save(self, *args, **kwargs):
        # Admins and Teachers are approved by default
        if self.role in [self.Role.ADMIN, self.Role.TEACHER] or self.is_superuser:
            self.is_approved = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.role})"


class Course(models.Model):
    name = models.CharField(max_length=50, unique=True) # e.g. Course 9, Course 10

    class Meta:
        verbose_name_plural = "Courses"

    def __str__(self):
        return self.name


class Batch(models.Model):
    name = models.CharField(max_length=50, unique=True) # e.g. A, B

    class Meta:
        verbose_name_plural = "Batches"

    def __str__(self):
        return self.name


class Subject(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class TeacherAssignment(models.Model):
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'role': User.Role.TEACHER}, related_name="teacher_assignments")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="teacher_assignments")
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="teacher_assignments")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="teacher_assignments")

    class Meta:
        unique_together = ('teacher', 'course', 'batch', 'subject')

    def __str__(self):
        return f"{self.teacher.get_full_name() or self.teacher.username} - {self.course.name} {self.batch.name} ({self.subject.name})"


class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="student_profile")
    course = models.ForeignKey(Course, on_delete=models.SET_NULL, null=True, blank=True, related_name="students")
    batch = models.ForeignKey(Batch, on_delete=models.SET_NULL, null=True, blank=True, related_name="students")

    def __str__(self):
        course_str = self.course.name if self.course else "Unassigned Course"
        batch_str = self.batch.name if self.batch else "Unassigned Batch"
        return f"{self.user.get_full_name() or self.user.username} [{course_str} - {batch_str}]"


class LiveClass(models.Model):
    class Status(models.TextChoices):
        SCHEDULED = 'SCHEDULED', 'Scheduled'
        CANCELLED = 'CANCELLED', 'Cancelled'
        IN_PROGRESS = 'IN_PROGRESS', 'In-Progress'
        COMPLETED = 'COMPLETED', 'Completed'

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    meeting_link = models.URLField()
    scheduled_at = models.DateTimeField()
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="live_classes")
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="live_classes")
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'role': User.Role.TEACHER})
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SCHEDULED)
    created_at = models.DateTimeField(auto_now_add=True)

    def is_active_now(self):
        return self.status == self.Status.IN_PROGRESS

    def __str__(self):
        return f"{self.title} ({self.course.name} {self.batch.name})"


class Attendance(models.Model):
    class Status(models.TextChoices):
        PRESENT = 'PRESENT', 'Present'
        ABSENT = 'ABSENT', 'Absent'

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="attendances")
    date = models.DateField(default=timezone.now)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PRESENT)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE)
    live_class = models.ForeignKey(LiveClass, on_delete=models.CASCADE, related_name="attendances")

    class Meta:
        unique_together = ('student', 'live_class')

    def __str__(self):
        return f"{self.student} - {self.date}: {self.status}"


class Assignment(models.Model):
    title = models.CharField(max_length=200)
    question_text = models.TextField(help_text="Single question prompt or assignment details")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="assignments")
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="assignments")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="assignments")
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'role': User.Role.TEACHER})
    total_marks = models.PositiveIntegerField(default=100)
    due_date = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Assignment: {self.title} ({self.course.name} {self.batch.name} - {self.subject.name})"


class AssignmentSubmission(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending Submission'
        SUBMITTED = 'SUBMITTED', 'Submitted'
        EVALUATED = 'EVALUATED', 'Evaluated'

    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="submissions")
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="assignment_submissions")
    file = models.FileField(upload_to="assignments/pdfs/", blank=True, null=True)
    obtained_marks = models.FloatField(blank=True, null=True)
    teacher_comments = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    is_published = models.BooleanField(default=False)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('assignment', 'student')

    def __str__(self):
        return f"{self.student} - {self.assignment.title} [{self.status}]"


class Exam(models.Model):
    class ExamType(models.TextChoices):
        DAILY_QUICK = 'DAILY_QUICK', 'Daily Quick Test'
        WEEKLY_QUIZ = 'WEEKLY_QUIZ', 'Weekly Quiz Test'
        MONTHLY_RECAP = 'MONTHLY_RECAP', 'Monthly Recap Test'

    class WeeklySubtype(models.TextChoices):
        RECAP_4_DAY = 'RECAP_4_DAY', '4-day Recap'
        RECAP_7_DAY = 'RECAP_7_DAY', '7-day Recap'

    title = models.CharField(max_length=200)
    exam_type = models.CharField(max_length=20, choices=ExamType.choices, default=ExamType.DAILY_QUICK)
    weekly_subtype = models.CharField(max_length=20, choices=WeeklySubtype.choices, blank=True, null=True)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="exams")
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="exams")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="exams")
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'role': User.Role.TEACHER})
    scheduled_at = models.DateTimeField(default=timezone.now)
    total_marks = models.PositiveIntegerField(default=100)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_exam_type_display()}: {self.title} ({self.course.name} {self.batch.name})"


class ExamQuestion(models.Model):
    class QuestionType(models.TextChoices):
        RADIO = 'RADIO', 'Multiple Choice (Radio)'
        FILE = 'FILE', 'PDF File Upload'

    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name="questions")
    question_text = models.TextField()
    question_type = models.CharField(max_length=10, choices=QuestionType.choices, default=QuestionType.RADIO)
    marks = models.PositiveIntegerField(default=10)
    options = models.JSONField(blank=True, null=True, default=list)
    correct_option = models.IntegerField(blank=True, null=True)

    def __str__(self):
        return f"Q: {self.question_text[:30]} ({self.exam.title})"


class ExamSubmission(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending Submission'
        SUBMITTED = 'SUBMITTED', 'Submitted'
        EVALUATED = 'EVALUATED', 'Evaluated'

    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name="submissions")
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="exam_submissions")
    score = models.FloatField(default=0.0)
    percentage = models.FloatField(default=0.0)
    teacher_comments = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    is_published = models.BooleanField(default=False)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('exam', 'student')

    def __str__(self):
        return f"{self.student} - {self.exam.title} [{self.status}]"


class ExamAnswer(models.Model):
    exam_submission = models.ForeignKey(ExamSubmission, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(ExamQuestion, on_delete=models.CASCADE)
    selected_option = models.IntegerField(blank=True, null=True)
    file_answer = models.FileField(upload_to="exams/pdfs/", blank=True, null=True)
    obtained_marks = models.FloatField(default=0.0)

    def __str__(self):
        return f"Answer for {self.question.question_text[:20]}"


class TeacherReview(models.Model):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="reviews")
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'role': User.Role.TEACHER}, related_name="reviews_received")
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    feedback_text = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'teacher')

    def __str__(self):
        return f"Review for {self.teacher} by {self.student} ({self.rating} stars)"


class YouTubeCredentials(models.Model):
    client_id = models.CharField(max_length=255, blank=True, help_text="Optional: override settings.YOUTUBE_CLIENT_ID")
    client_secret = models.CharField(max_length=255, blank=True, help_text="Optional: override settings.YOUTUBE_CLIENT_SECRET")
    refresh_token = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "YouTube Credentials"
        verbose_name_plural = "YouTube Credentials"

    def __str__(self):
        return f"YouTube Credentials (updated {self.updated_at.strftime('%Y-%m-%d %H:%M')})"


class RecordedVideo(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="recorded_videos")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="recorded_videos", null=True, blank=True)
    title = models.CharField(max_length=200, help_text="Class Name")
    description = models.TextField(blank=True)
    youtube_url = models.URLField(help_text="YouTube Video Link")
    created_at = models.DateTimeField(auto_now_add=True)
    
    # YouTube API Integration fields
    active_viewers = models.IntegerField(default=0, help_text="Number of active watchers")
    is_unlisted = models.BooleanField(default=False, help_text="Is video currently set to unlisted?")
    unlisted_at = models.DateTimeField(null=True, blank=True)

    def get_youtube_video_id(self):
        if not self.youtube_url:
            return None
        match = re.search(r'(?:v=|\/embed\/|youtu\.be\/)([a-zA-Z0-9_-]{11})', self.youtube_url)
        return match.group(1) if match else None

    def get_youtube_embed_url(self):
        video_id = self.get_youtube_video_id()
        if video_id:
            return f"https://www.youtube.com/embed/{video_id}"
        return self.youtube_url

    def __str__(self):
        return f"{self.title} ({self.course.name})"


# Student Ranking Helper Function
def get_student_ranking_metrics(student_profile):
    """
    Calculates Ranking of a student in a course+batch combination:
    SS (Success Score) is calculated based on:
    - Attendance (15%) - only completed classes
    - Homework (15%)
    - Daily Quiz (20%)
    - Weekly Quiz (20%)
    - Monthly Test (25%)
    (Weights scaled to 100% of available components)
    Returns: dict with 'rank', 'overall_score' (SS), 'academic_avg', 'attendance_perc', 'rank_score' (SS), 'total_students'
    """
    if not student_profile or not student_profile.course or not student_profile.batch:
        return {'rank': '-', 'overall_score': 0.0, 'academic_avg': 0.0, 'attendance_perc': 100.0, 'rank_score': 0.0, 'total_students': 0}

    course = student_profile.course
    batch = student_profile.batch
    peers = StudentProfile.objects.filter(course=course, batch=batch)

    scores_list = []

    for peer in peers:
        # Calculate Average Daily Quiz Score %
        daily_quiz_avg = ExamSubmission.objects.filter(
            student=peer,
            exam__course=course,
            exam__batch=batch,
            exam__exam_type=Exam.ExamType.DAILY_QUICK,
            is_published=True
        ).aggregate(Avg('percentage'))['percentage__avg']

        # Calculate Day-4 and Day-7 Weekly Quizzes
        day_4_avg = ExamSubmission.objects.filter(
            student=peer,
            exam__course=course,
            exam__batch=batch,
            exam__exam_type=Exam.ExamType.WEEKLY_QUIZ,
            exam__weekly_subtype=Exam.WeeklySubtype.RECAP_4_DAY,
            is_published=True
        ).aggregate(Avg('percentage'))['percentage__avg']

        day_7_avg = ExamSubmission.objects.filter(
            student=peer,
            exam__course=course,
            exam__batch=batch,
            exam__exam_type=Exam.ExamType.WEEKLY_QUIZ,
            exam__weekly_subtype=Exam.WeeklySubtype.RECAP_7_DAY,
            is_published=True
        ).aggregate(Avg('percentage'))['percentage__avg']

        # Weekly Quiz Score % = (Day-4 Quiz × 40%) + (Day-7 Quiz × 60%)
        if day_4_avg is not None and day_7_avg is not None:
            weekly_quiz_avg = (float(day_4_avg) * 0.40) + (float(day_7_avg) * 0.60)
        elif day_4_avg is not None:
            weekly_quiz_avg = float(day_4_avg)
        elif day_7_avg is not None:
            weekly_quiz_avg = float(day_7_avg)
        else:
            weekly_quiz_avg = None

        # Calculate Average Monthly Recap Score %
        monthly_mock_avg = ExamSubmission.objects.filter(
            student=peer,
            exam__course=course,
            exam__batch=batch,
            exam__exam_type=Exam.ExamType.MONTHLY_RECAP,
            is_published=True
        ).aggregate(Avg('percentage'))['percentage__avg']

        # Calculate Average Assignment Score %
        asgn_subs = AssignmentSubmission.objects.filter(
            student=peer,
            assignment__course=course,
            assignment__batch=batch,
            is_published=True
        ).select_related('assignment')
        
        asgn_perc_sum = 0.0
        asgn_count = 0
        for sub in asgn_subs:
            if sub.assignment.total_marks > 0 and sub.obtained_marks is not None:
                asgn_perc_sum += (sub.obtained_marks / sub.assignment.total_marks) * 100.0
                asgn_count += 1
        asgn_avg = (asgn_perc_sum / asgn_count) if asgn_count > 0 else None

        # Calculate Attendance % based on COMPLETED live classes
        total_live_classes = LiveClass.objects.filter(course=course, batch=batch, status=LiveClass.Status.COMPLETED).count()
        present_att = Attendance.objects.filter(
            student=peer,
            status=Attendance.Status.PRESENT,
            live_class__course=course,
            live_class__batch=batch,
            live_class__status=LiveClass.Status.COMPLETED
        ).count()
        att_perc = (present_att / total_live_classes * 100.0) if total_live_classes > 0 else 100.0

        total_marked_classes = Attendance.objects.filter(
            student=peer,
            live_class__course=course,
            live_class__batch=batch,
            live_class__status=LiveClass.Status.COMPLETED
        ).count()

        # Calculate SS Score (Weights: Attendance: 15, Homework: 15, Daily Quiz: 20, Weekly Quiz: 20, Monthly Mock: 25)
        # Scaled weights (proportional to 100% of available components)
        components = []
        if total_marked_classes > 0:
            components.append((15.0, float(att_perc)))
        if asgn_avg is not None:
            components.append((15.0, float(asgn_avg)))
        if daily_quiz_avg is not None:
            components.append((20.0, float(daily_quiz_avg)))
        if weekly_quiz_avg is not None:
            components.append((20.0, float(weekly_quiz_avg)))
        if monthly_mock_avg is not None:
            components.append((25.0, float(monthly_mock_avg)))

        total_weight = sum(c[0] for c in components)
        fss = sum((c[0] / total_weight) * c[1] for c in components) if total_weight > 0 else 0.0

        # Calculate unweighted Academic Average Score %
        grades = []
        if asgn_avg is not None:
            grades.append(float(asgn_avg))
        if daily_quiz_avg is not None:
            grades.append(float(daily_quiz_avg))
        if weekly_quiz_avg is not None:
            grades.append(float(weekly_quiz_avg))
        if monthly_mock_avg is not None:
            grades.append(float(monthly_mock_avg))
        academic_avg = sum(grades) / len(grades) if grades else 0.0

        scores_list.append({
            'student_id': peer.id,
            'overall_score': round(fss, 1),
            'academic_avg': round(academic_avg, 1),
            'attendance_perc': round(att_perc, 1),
            'rank_score': round(fss, 2)
        })

    # Sort students descending by rank_score (FSS)
    scores_list.sort(key=lambda x: x['rank_score'], reverse=True)

    current_metrics = {'rank': '-', 'overall_score': 0.0, 'academic_avg': 0.0, 'attendance_perc': 100.0, 'rank_score': 0.0, 'total_students': len(peers)}
    for index, item in enumerate(scores_list):
        if item['student_id'] == student_profile.id:
            current_metrics = {
                'rank': index + 1,
                'overall_score': item['overall_score'],
                'academic_avg': item['academic_avg'],
                'attendance_perc': item['attendance_perc'],
                'rank_score': item['rank_score'],
                'total_students': len(peers)
            }
            break

    return current_metrics
