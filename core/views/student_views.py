from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Avg

from core.models import (
    User, StudentProfile, LiveClass, Assignment, AssignmentSubmission,
    Exam, ExamQuestion, ExamSubmission, ExamAnswer, TeacherReview, Attendance,
    RecordedPlaylist, RecordedVideo, StudentRecordedPlaylist, get_student_ranking_metrics
)

def student_required(view_func):
    @login_required
    def _wrapped(request, *args, **kwargs):
        if request.user.role != User.Role.STUDENT and not request.user.is_superuser:
            messages.error(request, "Access denied. Student privileges required.")
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return _wrapped

def is_ajax(request):
    return request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.content_type == 'application/json'

@student_required
def student_dashboard(request):
    student_profile = get_object_or_404(StudentProfile, user=request.user)
    cb = student_profile.class_batch

    now = timezone.now()
    current_year, current_month = now.year, now.month

    # Quick view widgets
    next_live_class = LiveClass.objects.filter(class_batch=cb, scheduled_at__gte=now).order_by('scheduled_at').first() if cb else None
    next_exam = Exam.objects.filter(class_batch=cb, scheduled_at__gte=now).order_by('scheduled_at').first() if cb else None
    next_assignment = Assignment.objects.filter(class_batch=cb, due_date__gte=now).order_by('due_date').first() if cb else None

    # Performance Graph Data (Current Month)
    exam_subs = ExamSubmission.objects.filter(
        student=student_profile,
        submitted_at__year=current_year,
        submitted_at__month=current_month,
        is_published=True
    ).order_by('submitted_at')

    graph_labels = [es.exam.title[:15] for es in exam_subs]
    graph_data = [es.percentage for es in exam_subs]

    # Combined Table Items (Live Classes, Assignments, Exams)
    items = []

    if cb:
        # Live Classes
        live_classes = LiveClass.objects.filter(class_batch=cb).order_by('-scheduled_at')
        for lc in live_classes:
            # Check attendance
            att = Attendance.objects.filter(student=student_profile, date=lc.scheduled_at.date()).first()
            status = 'Attended' if (att and att.status == Attendance.Status.PRESENT) else 'Absent' if (lc.scheduled_at < now) else 'Scheduled'
            items.append({
                'type': 'Live Class',
                'id': lc.id,
                'name': lc.title,
                'datetime': lc.scheduled_at,
                'status': status,
                'obj': lc,
                'can_join': lc.is_active_now(),
            })

        # Assignments
        assignments = Assignment.objects.filter(class_batch=cb).order_by('-due_date')
        for a in assignments:
            sub = AssignmentSubmission.objects.filter(assignment=a, student=student_profile).first()
            status = sub.status if sub else 'PENDING'
            items.append({
                'type': 'Assignment',
                'id': a.id,
                'name': a.title,
                'datetime': a.due_date,
                'status': status,
                'obj': a,
                'sub': sub,
            })

        # Exams
        exams = Exam.objects.filter(class_batch=cb).order_by('-scheduled_at')
        for e in exams:
            sub = ExamSubmission.objects.filter(exam=e, student=student_profile).first()
            status = sub.status if sub else 'PENDING'
            items.append({
                'type': 'Exam',
                'id': e.id,
                'name': e.title,
                'datetime': e.scheduled_at,
                'status': status,
                'obj': e,
                'sub': sub,
            })

    # Sort combined items by datetime
    items.sort(key=lambda x: x['datetime'], reverse=True)

    # Student Ranking Metrics
    ranking_metrics = get_student_ranking_metrics(student_profile)

    # Assigned Recorded Playlists
    assigned_playlists = [sp.playlist for sp in student_profile.assigned_playlists.select_related('playlist').prefetch_related('playlist__videos').all()]

    context = {
        'student_profile': student_profile,
        'next_live_class': next_live_class,
        'next_exam': next_exam,
        'next_assignment': next_assignment,
        'graph_labels': graph_labels,
        'graph_data': graph_data,
        'items': items,
        'ranking_metrics': ranking_metrics,
        'assigned_playlists': assigned_playlists,
    }
    return render(request, 'student/dashboard.html', context)


@student_required
def take_exam(request, exam_id):
    student_profile = get_object_or_404(StudentProfile, user=request.user)
    exam = get_object_or_404(Exam, id=exam_id, class_batch=student_profile.class_batch)

    # Check existing submission
    submission, created = ExamSubmission.objects.get_or_create(
        exam=exam,
        student=student_profile,
        defaults={'status': ExamSubmission.Status.PENDING}
    )

    if submission.status in [ExamSubmission.Status.SUBMITTED, ExamSubmission.Status.EVALUATED]:
        messages.info(request, "You have already completed this exam.")
        return redirect('student_dashboard')

    if request.method == 'POST':
        total_score = 0.0

        for q in exam.questions.all():
            ans_obj, _ = ExamAnswer.objects.get_or_create(exam_submission=submission, question=q)
            if q.question_type == ExamQuestion.QuestionType.RADIO:
                selected = request.POST.get(f'question_{q.id}')
                if selected is not None:
                    ans_obj.selected_option = int(selected)
                    if int(selected) == q.correct_option:
                        ans_obj.obtained_marks = float(q.marks)
                    else:
                        ans_obj.obtained_marks = 0.0
                    total_score += ans_obj.obtained_marks
                    ans_obj.save()
            elif q.question_type == ExamQuestion.QuestionType.FILE:
                file_up = request.FILES.get(f'question_file_{q.id}')
                if file_up:
                    ans_obj.file_answer = file_up
                    ans_obj.save()

        submission.score = total_score
        submission.percentage = round((total_score / exam.total_marks * 100), 2) if exam.total_marks > 0 else 0.0

        if exam.exam_type == Exam.ExamType.DAILY_QUICK:
            # Auto-graded MCQ is evaluated and published instantly
            submission.status = ExamSubmission.Status.EVALUATED
            submission.is_published = True
        else:
            # Monthly Recap submission requires teacher review for file uploads
            submission.status = ExamSubmission.Status.SUBMITTED
            submission.is_published = False

        submission.save()

        msg = "Exam submitted successfully!"
        if is_ajax(request):
            return JsonResponse({'success': True, 'message': msg, 'redirect_url': '/student/'})
        messages.success(request, msg)
        return redirect('student_dashboard')

    questions = exam.questions.all()
    context = {
        'exam': exam,
        'questions': questions,
        'submission': submission,
    }
    return render(request, 'student/take_exam.html', context)


@student_required
def submit_assignment_view(request, assignment_id):
    student_profile = get_object_or_404(StudentProfile, user=request.user)
    assignment = get_object_or_404(Assignment, id=assignment_id, class_batch=student_profile.class_batch)

    if request.method == 'POST':
        file_up = request.FILES.get('assignment_file')
        if not file_up:
            msg = "Please select a PDF file to upload."
            if is_ajax(request):
                return JsonResponse({'success': False, 'error': msg})
            messages.error(request, msg)
            return redirect('student_dashboard')

        sub, _ = AssignmentSubmission.objects.get_or_create(
            assignment=assignment,
            student=student_profile
        )
        sub.file = file_up
        sub.status = AssignmentSubmission.Status.SUBMITTED
        sub.save()

        msg = "Assignment PDF submitted successfully."
        if is_ajax(request):
            return JsonResponse({'success': True, 'message': msg, 'redirect_url': '/student/'})
        messages.success(request, msg)
        return redirect('student_dashboard')

    return redirect('student_dashboard')


@student_required
def student_reviews(request):
    student_profile = get_object_or_404(StudentProfile, user=request.user)
    cb = student_profile.class_batch

    # Find teachers student interacted with
    teacher_ids = list(User.objects.filter(
        role=User.Role.TEACHER,
        teacher_assignments__class_batch=cb
    ).values_list('id', flat=True).distinct())

    teachers = User.objects.filter(id__in=teacher_ids)
    existing_reviews = {r.teacher_id: r for r in TeacherReview.objects.filter(student=student_profile)}

    if request.method == 'POST':
        teacher_id = request.POST.get('teacher_id')
        rating = request.POST.get('rating', 5)
        feedback_text = request.POST.get('feedback_text', '').strip()

        teacher = get_object_or_404(User, id=teacher_id, role=User.Role.TEACHER)
        if teacher_id in existing_reviews:
            msg = "You have already submitted a review for this teacher."
            if is_ajax(request):
                return JsonResponse({'success': False, 'error': msg})
            messages.error(request, msg)
        else:
            TeacherReview.objects.create(
                student=student_profile,
                teacher=teacher,
                rating=int(rating),
                feedback_text=feedback_text
            )
            msg = "Thank you! Your teacher review has been submitted."
            if is_ajax(request):
                return JsonResponse({'success': True, 'message': msg})
            messages.success(request, msg)
            return redirect('student_reviews')

    teacher_list = []
    for t in teachers:
        review = existing_reviews.get(t.id)
        teacher_list.append({
            'obj': t,
            'has_reviewed': review is not None,
            'review': review,
        })

    context = {
        'teacher_list': teacher_list,
    }
    return render(request, 'student/reviews.html', context)
