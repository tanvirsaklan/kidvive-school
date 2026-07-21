from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from django.db.models import Avg, Sum
import re

class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'Admin'
        TEACHER = 'TEACHER', 'Teacher'
        STUDENT = 'STUDENT', 'Student'
        PARENT = 'PARENT', 'Parent'

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT)
    phone = models.CharField(max_length=20, blank=True, null=True)
    is_approved = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        # Admins and Teachers are approved by default
        if self.role in [self.Role.ADMIN, self.Role.TEACHER] or self.is_superuser:
            self.is_approved = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.role})"


class SchoolClass(models.Model):
    name = models.CharField(max_length=50, unique=True) # e.g. Class 9, Class 10

    class Meta:
        verbose_name_plural = "School Classes"

    def __str__(self):
        return self.name


class Batch(models.Model):
    name = models.CharField(max_length=50, unique=True) # e.g. A, B

    class Meta:
        verbose_name_plural = "Batches"

    def __str__(self):
        return self.name


class ClassBatch(models.Model):
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name="batches")
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="classes")

    class Meta:
        unique_together = ('school_class', 'batch')
        verbose_name_plural = "Class Batches"

    def __str__(self):
        return f"{self.school_class.name} {self.batch.name}"


class Subject(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class TeacherAssignment(models.Model):
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'role': User.Role.TEACHER}, related_name="teacher_assignments")
    class_batch = models.ForeignKey(ClassBatch, on_delete=models.CASCADE, related_name="teacher_assignments")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="teacher_assignments")

    class Meta:
        unique_together = ('teacher', 'class_batch', 'subject')

    def __str__(self):
        return f"{self.teacher.get_full_name() or self.teacher.username} - {self.class_batch} ({self.subject.name})"


class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="student_profile")
    class_batch = models.ForeignKey(ClassBatch, on_delete=models.SET_NULL, null=True, blank=True, related_name="students")
    parent_email_input = models.EmailField(blank=True, null=True)

    def __str__(self):
        class_str = str(self.class_batch) if self.class_batch else "Unassigned Class"
        return f"{self.user.get_full_name() or self.user.username} [{class_str}]"


class ParentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="parent_profile")
    child_email_input = models.EmailField(blank=True, null=True)
    children = models.ManyToManyField(StudentProfile, blank=True, related_name="parents")

    def __str__(self):
        return f"Parent: {self.user.get_full_name() or self.user.username}"


class LiveClass(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    meeting_link = models.URLField()
    scheduled_at = models.DateTimeField()
    class_batch = models.ForeignKey(ClassBatch, on_delete=models.CASCADE, related_name="live_classes")
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'role': User.Role.TEACHER})
    created_at = models.DateTimeField(auto_now_add=True)

    def is_active_now(self):
        now = timezone.now()
        # Active if within 1 hour window of scheduled time
        return abs((now - self.scheduled_at).total_seconds()) <= 3600

    def __str__(self):
        return f"{self.title} ({self.class_batch})"


class Attendance(models.Model):
    class Status(models.TextChoices):
        PRESENT = 'PRESENT', 'Present'
        ABSENT = 'ABSENT', 'Absent'

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="attendances")
    date = models.DateField(default=timezone.now)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PRESENT)
    class_batch = models.ForeignKey(ClassBatch, on_delete=models.CASCADE)
    live_class = models.ForeignKey(LiveClass, on_delete=models.SET_NULL, null=True, blank=True, related_name="attendances")

    class Meta:
        unique_together = ('student', 'date', 'class_batch')

    def __str__(self):
        return f"{self.student} - {self.date}: {self.status}"


class Assignment(models.Model):
    title = models.CharField(max_length=200)
    question_text = models.TextField(help_text="Single question prompt or assignment details")
    class_batch = models.ForeignKey(ClassBatch, on_delete=models.CASCADE, related_name="assignments")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="assignments")
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'role': User.Role.TEACHER})
    total_marks = models.PositiveIntegerField(default=100)
    due_date = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Assignment: {self.title} ({self.class_batch} - {self.subject.name})"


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
        MONTHLY_RECAP = 'MONTHLY_RECAP', 'Monthly Recap Test'

    title = models.CharField(max_length=200)
    exam_type = models.CharField(max_length=20, choices=ExamType.choices, default=ExamType.DAILY_QUICK)
    class_batch = models.ForeignKey(ClassBatch, on_delete=models.CASCADE, related_name="exams")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="exams")
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, limit_choices_to={'role': User.Role.TEACHER})
    scheduled_at = models.DateTimeField(default=timezone.now)
    total_marks = models.PositiveIntegerField(default=100)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_exam_type_display()}: {self.title} ({self.class_batch})"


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


# Recorded Classes Models (Admin Only Management)
class RecordedPlaylist(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class RecordedVideo(models.Model):
    playlist = models.ForeignKey(RecordedPlaylist, on_delete=models.CASCADE, related_name="videos")
    title = models.CharField(max_length=200, help_text="Class Name")
    description = models.TextField(blank=True)
    youtube_url = models.URLField(blank=True, null=True, help_text="YouTube Video Link")
    video_file = models.FileField(upload_to="videos/", blank=True, null=True, help_text="Optional local video file in /media/videos/")
    created_at = models.DateTimeField(auto_now_add=True)

    def get_youtube_embed_url(self):
        if not self.youtube_url:
            return ""
        # Match youtube video ID from various URL patterns
        pattern = r'(?:v=|\/embed\/|\/1.1\/|\/v\/|https:\/\/youtu\.be\/|\/watch\?v=|\&v=)([^#\&\?]*)*'
        match = re.search(r'(?:v=|\/embed\/|youtu\.be\/)([a-zA-Z0-9_-]{11})', self.youtube_url)
        if match:
            return f"https://www.youtube.com/embed/{match.group(1)}"
        return self.youtube_url

    def __str__(self):
        return f"{self.title} ({self.playlist.title})"


class StudentRecordedPlaylist(models.Model):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="assigned_playlists")
    playlist = models.ForeignKey(RecordedPlaylist, on_delete=models.CASCADE, related_name="assigned_students")
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'playlist')

    def __str__(self):
        return f"{self.student} -> {self.playlist}"


# Student Ranking Helper Function
def get_student_ranking_metrics(student_profile):
    """
    Calculates Ranking of a student in a class+batch combination:
    Ranking Score = (overall percentage average score of that student) * (attendance percentage / 100)
    Returns: dict with 'rank', 'overall_score', 'attendance_perc', 'rank_score', 'total_students'
    """
    if not student_profile or not student_profile.class_batch:
        return {'rank': '-', 'overall_score': 0.0, 'attendance_perc': 100.0, 'rank_score': 0.0, 'total_students': 0}

    cb = student_profile.class_batch
    peers = StudentProfile.objects.filter(class_batch=cb)

    scores_list = []

    for peer in peers:
        # Calculate Average Exam Score %
        exam_avg = ExamSubmission.objects.filter(
            student=peer,
            is_published=True
        ).aggregate(Avg('percentage'))['percentage__avg']

        # Calculate Average Assignment Score %
        asgn_subs = AssignmentSubmission.objects.filter(
            student=peer,
            is_published=True
        ).select_related('assignment')
        
        asgn_perc_sum = 0.0
        asgn_count = 0
        for sub in asgn_subs:
            if sub.assignment.total_marks > 0 and sub.obtained_marks is not None:
                asgn_perc_sum += (sub.obtained_marks / sub.assignment.total_marks) * 100.0
                asgn_count += 1
        asgn_avg = (asgn_perc_sum / asgn_count) if asgn_count > 0 else None

        # Combine Overall Score %
        if exam_avg is not None and asgn_avg is not None:
            overall_score = (exam_avg + asgn_avg) / 2.0
        elif exam_avg is not None:
            overall_score = float(exam_avg)
        elif asgn_avg is not None:
            overall_score = float(asgn_avg)
        else:
            overall_score = 0.0

        # Calculate Attendance %
        total_att = Attendance.objects.filter(student=peer).count()
        present_att = Attendance.objects.filter(student=peer, status=Attendance.Status.PRESENT).count()
        att_perc = (present_att / total_att * 100.0) if total_att > 0 else 100.0

        # Formula: (Overall percentage average score) * (Attendance percentage / 100.0)
        rank_score = round(overall_score * (att_perc / 100.0), 2)

        scores_list.append({
            'student_id': peer.id,
            'overall_score': round(overall_score, 1),
            'attendance_perc': round(att_perc, 1),
            'rank_score': rank_score
        })

    # Sort students descending by rank_score
    scores_list.sort(key=lambda x: x['rank_score'], reverse=True)

    current_metrics = {'rank': '-', 'overall_score': 0.0, 'attendance_perc': 100.0, 'rank_score': 0.0, 'total_students': len(peers)}
    for index, item in enumerate(scores_list):
        if item['student_id'] == student_profile.id:
            current_metrics = {
                'rank': index + 1,
                'overall_score': item['overall_score'],
                'attendance_perc': item['attendance_perc'],
                'rank_score': item['rank_score'],
                'total_students': len(peers)
            }
            break

    return current_metrics
