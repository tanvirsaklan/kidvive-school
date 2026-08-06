from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
import json

from core.models import (
    User, Course, Batch, Subject, TeacherAssignment, StudentProfile,
    LiveClass, Attendance, Assignment, AssignmentSubmission, Exam, ExamQuestion,
    ExamSubmission, ExamAnswer
)

def teacher_required(view_func):
    @login_required
    def _wrapped(request, *args, **kwargs):
        if request.user.role != User.Role.TEACHER and not request.user.is_superuser:
            messages.error(request, "Access denied. Teacher privileges required.")
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return _wrapped

def is_ajax(request):
    return request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.content_type == 'application/json'

@teacher_required
def teacher_dashboard(request):
    teacher = request.user
    assignments = TeacherAssignment.objects.filter(teacher=teacher).select_related('course', 'batch', 'subject')
    
    live_classes = LiveClass.objects.filter(
        teacher=teacher,
        status__in=[LiveClass.Status.SCHEDULED, LiveClass.Status.IN_PROGRESS]
    ).order_by('-scheduled_at')[:5]
    recent_assignments = Assignment.objects.filter(teacher=teacher).order_by('-created_at')[:5]
    recent_exams = Exam.objects.filter(teacher=teacher).order_by('-created_at')[:5]

    unevaluated_assignments = AssignmentSubmission.objects.filter(
        assignment__teacher=teacher,
        status=AssignmentSubmission.Status.SUBMITTED
    ).select_related('assignment', 'student__user').order_by('submitted_at')

    unevaluated_exams = ExamSubmission.objects.filter(
        exam__teacher=teacher,
        status=ExamSubmission.Status.SUBMITTED
    ).select_related('exam', 'student__user').order_by('submitted_at')

    context = {
        'teacher_assignments': assignments,
        'live_classes': live_classes,
        'recent_assignments': recent_assignments,
        'recent_exams': recent_exams,
        'unevaluated_assignments': unevaluated_assignments,
        'unevaluated_exams': unevaluated_exams,
    }
    return render(request, 'teacher/dashboard.html', context)


@teacher_required
def teacher_live_classes(request):
    teacher = request.user
    teacher_assignments = TeacherAssignment.objects.filter(teacher=teacher).select_related('course', 'batch')
    
    # Get distinct (course, batch) pairs
    assigned_course_batches = []
    seen = set()
    for ta in teacher_assignments:
        pair = (ta.course, ta.batch)
        if pair not in seen:
            seen.add(pair)
            assigned_course_batches.append({'course': ta.course, 'batch': ta.batch})

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'edit_live_class':
            lc_id = request.POST.get('id')
            lc = get_object_or_404(LiveClass, id=lc_id, teacher=teacher)
            lc.title = request.POST.get('title', '').strip()
            lc.description = request.POST.get('description', '').strip()
            lc.meeting_link = request.POST.get('meeting_link', '').strip()
            scheduled_at = request.POST.get('scheduled_at')
            if scheduled_at:
                lc.scheduled_at = scheduled_at
            status = request.POST.get('status')
            if status in LiveClass.Status.values:
                lc.status = status
            lc.save()
            msg = "Live class updated successfully."
            if is_ajax(request):
                return JsonResponse({'success': True, 'message': msg})
            messages.success(request, msg)

        else:
            title = request.POST.get('title', '').strip()
            description = request.POST.get('description', '').strip()
            meeting_link = request.POST.get('meeting_link', '').strip()
            scheduled_at = request.POST.get('scheduled_at')
            course_batch = request.POST.get('course_batch') # format: "course_id:batch_id"

            if title and meeting_link and scheduled_at and course_batch:
                c_id, b_id = map(int, course_batch.split(':'))
                course = get_object_or_404(Course, id=c_id)
                batch = get_object_or_404(Batch, id=b_id)
                
                LiveClass.objects.create(
                    title=title,
                    description=description,
                    meeting_link=meeting_link,
                    scheduled_at=scheduled_at,
                    course=course,
                    batch=batch,
                    teacher=teacher
                )
                msg = "Live class scheduled successfully."
                if is_ajax(request):
                    return JsonResponse({'success': True, 'message': msg})
                messages.success(request, msg)

        return redirect('teacher_live_classes')

    live_classes = LiveClass.objects.filter(teacher=teacher).order_by('-scheduled_at')
    context = {
        'live_classes': live_classes,
        'assigned_course_batches': assigned_course_batches,
    }
    return render(request, 'teacher/live_classes.html', context)


@teacher_required
def teacher_assignments(request):
    teacher = request.user
    teacher_assignments = TeacherAssignment.objects.filter(teacher=teacher).select_related('course', 'batch', 'subject')

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'create_assignment':
            title = request.POST.get('title', '').strip()
            question_text = request.POST.get('question_text', '').strip()
            assignment_pair = request.POST.get('assignment_pair') # format: "course_id:batch_id:subject_id"
            total_marks = request.POST.get('total_marks', 100)
            due_date = request.POST.get('due_date')

            if title and question_text and assignment_pair and due_date:
                c_id, b_id, sub_id = map(int, assignment_pair.split(':'))
                course = get_object_or_404(Course, id=c_id)
                batch = get_object_or_404(Batch, id=b_id)
                sub = get_object_or_404(Subject, id=sub_id)

                Assignment.objects.create(
                    title=title,
                    question_text=question_text,
                    course=course,
                    batch=batch,
                    subject=sub,
                    teacher=teacher,
                    total_marks=total_marks,
                    due_date=due_date
                )
                msg = "Assignment created successfully."
                if is_ajax(request):
                    return JsonResponse({'success': True, 'message': msg})
                messages.success(request, msg)

        elif action == 'edit_assignment':
            asgn_id = request.POST.get('id')
            asgn = get_object_or_404(Assignment, id=asgn_id, teacher=teacher)
            asgn.title = request.POST.get('title', '').strip()
            asgn.question_text = request.POST.get('question_text', '').strip()
            asgn.total_marks = int(request.POST.get('total_marks', 100))
            due_date = request.POST.get('due_date')
            if due_date:
                asgn.due_date = due_date
            asgn.save()
            msg = "Assignment updated successfully."
            if is_ajax(request):
                return JsonResponse({'success': True, 'message': msg})
            messages.success(request, msg)

        elif action == 'grade_submission':
            submission_id = request.POST.get('submission_id')
            obtained_marks = request.POST.get('obtained_marks')
            teacher_comments = request.POST.get('teacher_comments', '').strip()

            sub = get_object_or_404(AssignmentSubmission, id=submission_id)
            sub.obtained_marks = float(obtained_marks) if obtained_marks else 0.0
            sub.teacher_comments = teacher_comments
            sub.status = AssignmentSubmission.Status.EVALUATED
            sub.is_published = True
            sub.save()

            msg = "Submission marks and comments updated."
            if is_ajax(request):
                return JsonResponse({'success': True, 'message': msg})
            messages.success(request, msg)

        return redirect('teacher_assignments')

    assignments = Assignment.objects.filter(teacher=teacher).order_by('-due_date')
    
    selected_assignment_id = request.GET.get('assignment_id')
    selected_assignment = None
    submissions = []

    if selected_assignment_id:
        selected_assignment = get_object_or_404(Assignment, id=selected_assignment_id, teacher=teacher)
        submissions = AssignmentSubmission.objects.filter(assignment=selected_assignment).select_related('student__user')

    context = {
        'assignments': assignments,
        'teacher_assignments': teacher_assignments,
        'selected_assignment': selected_assignment,
        'submissions': submissions,
    }
    return render(request, 'teacher/assignments.html', context)


@teacher_required
def teacher_exams(request):
    teacher = request.user
    teacher_assignments = TeacherAssignment.objects.filter(teacher=teacher).select_related('course', 'batch', 'subject')

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'edit_exam':
            exam_id = request.POST.get('id')
            ex = get_object_or_404(Exam, id=exam_id, teacher=teacher)
            ex.title = request.POST.get('title', '').strip()
            try:
                ex.duration_minutes = int(request.POST.get('duration_minutes', 5))
            except ValueError:
                ex.duration_minutes = 5
            
            questions_json = request.POST.get('questions_data')
            if questions_json:
                questions_data = json.loads(questions_json)
                total_marks = sum(int(q.get('marks', 10)) for q in questions_data)
                ex.total_marks = total_marks
                
                # Delete existing questions and recreate them
                ex.questions.all().delete()
                for q in questions_data:
                    ExamQuestion.objects.create(
                        exam=ex,
                        question_text=q.get('question_text', ''),
                        question_type=q.get('question_type', ExamQuestion.QuestionType.RADIO),
                        marks=int(q.get('marks', 10)),
                        options=q.get('options', []),
                        correct_option=int(q.get('correct_option', 0)) if q.get('correct_option') is not None else None
                    )
            else:
                ex.total_marks = int(request.POST.get('total_marks', 100))
                
            weekly_subtype = request.POST.get('weekly_subtype')
            if weekly_subtype:
                ex.weekly_subtype = weekly_subtype
            else:
                ex.weekly_subtype = None

            scheduled_at = request.POST.get('scheduled_at')
            if scheduled_at:
                ex.scheduled_at = scheduled_at
            ex.save()
            msg = "Exam updated successfully."
            if is_ajax(request):
                return JsonResponse({'success': True, 'message': msg})
            messages.success(request, msg)

        else:
            title = request.POST.get('title', '').strip()
            exam_type = request.POST.get('exam_type', Exam.ExamType.DAILY_QUICK)
            weekly_subtype = request.POST.get('weekly_subtype')
            assignment_pair = request.POST.get('assignment_pair') # format: "course_id:batch_id:subject_id"
            scheduled_at = request.POST.get('scheduled_at')
            questions_json = request.POST.get('questions_data')
 
            if title and assignment_pair and questions_json:
                c_id, b_id, sub_id = map(int, assignment_pair.split(':'))
                course = get_object_or_404(Course, id=c_id)
                batch = get_object_or_404(Batch, id=b_id)
                sub = get_object_or_404(Subject, id=sub_id)
 
                questions_data = json.loads(questions_json)
                total_marks = sum(int(q.get('marks', 10)) for q in questions_data)
 
                try:
                    duration_minutes = int(request.POST.get('duration_minutes', 5))
                except ValueError:
                    duration_minutes = 5

                exam = Exam.objects.create(
                    title=title,
                    exam_type=exam_type,
                    weekly_subtype=weekly_subtype if exam_type == Exam.ExamType.WEEKLY_QUIZ else None,
                    course=course,
                    batch=batch,
                    subject=sub,
                    teacher=teacher,
                    scheduled_at=scheduled_at or timezone.now(),
                    total_marks=total_marks,
                    duration_minutes=duration_minutes
                )
 
                for q in questions_data:
                    ExamQuestion.objects.create(
                        exam=exam,
                        question_text=q.get('question_text', ''),
                        question_type=q.get('question_type', ExamQuestion.QuestionType.RADIO),
                        marks=int(q.get('marks', 10)),
                        options=q.get('options', []),
                        correct_option=int(q.get('correct_option', 0)) if q.get('correct_option') is not None else None
                    )
 
                msg = f"{exam.get_exam_type_display()} created successfully."
                if is_ajax(request):
                    return JsonResponse({'success': True, 'message': msg})
                messages.success(request, msg)

        return redirect('teacher_exams')

    exams = Exam.objects.filter(teacher=teacher).order_by('-scheduled_at')
    context = {
        'exams': exams,
        'teacher_assignments': teacher_assignments,
    }
    return render(request, 'teacher/exams.html', context)


@teacher_required
def teacher_exam_submissions(request, exam_id):
    teacher = request.user
    exam = get_object_or_404(Exam, id=exam_id, teacher=teacher)
    submissions = ExamSubmission.objects.filter(exam=exam).select_related('student__user').order_by('-submitted_at')

    context = {
        'exam': exam,
        'submissions': submissions,
    }
    return render(request, 'teacher/exam_submissions.html', context)


@teacher_required
def teacher_grade_exam_submission(request, submission_id):
    teacher = request.user
    submission = get_object_or_404(ExamSubmission, id=submission_id, exam__teacher=teacher)

    if request.method == 'POST':
        if submission.is_published:
            msg = "This submission marks have already been published and locked."
            if is_ajax(request):
                return JsonResponse({'success': False, 'error': msg})
            messages.error(request, msg)
            return redirect('teacher_grade_exam_submission', submission_id=submission.id)

        teacher_comments = request.POST.get('teacher_comments', '').strip()
        publish = request.POST.get('publish') == 'true'

        total_score = 0.0
        for answer in submission.answers.select_related('question').all():
            if answer.question.question_type == ExamQuestion.QuestionType.RADIO:
                if answer.selected_option is not None and answer.selected_option == answer.question.correct_option:
                    answer.obtained_marks = float(answer.question.marks)
                else:
                    answer.obtained_marks = 0.0
                answer.save()
            elif answer.question.question_type == ExamQuestion.QuestionType.FILE:
                m = request.POST.get(f'marks_{answer.id}', 0.0)
                answer.obtained_marks = float(m)
                answer.save()

            total_score += answer.obtained_marks

        submission.score = total_score
        submission.percentage = round((total_score / submission.exam.total_marks * 100), 2) if submission.exam.total_marks > 0 else 0.0
        submission.teacher_comments = teacher_comments
        submission.status = ExamSubmission.Status.EVALUATED
        if publish:
            submission.is_published = True

        submission.save()

        msg = "Marks published and locked!" if submission.is_published else "Draft evaluation saved."
        if is_ajax(request):
            return JsonResponse({'success': True, 'message': msg})
        messages.success(request, msg)
        return redirect('teacher_exam_submissions', exam_id=submission.exam.id)

    answers = submission.answers.select_related('question').all()
    context = {
        'submission': submission,
        'answers': answers,
    }
    return render(request, 'teacher/grade_exam.html', context)


@teacher_required
def teacher_attendance_sheet(request):
    """View to load student list, create, and edit attendance sheets for live classes."""
    teacher = request.user
    teacher_assignments = TeacherAssignment.objects.filter(teacher=teacher).select_related('course', 'batch')
    
    # Get distinct (course, batch) pairs
    assigned_course_batches = []
    seen = set()
    for ta in teacher_assignments:
        pair = (ta.course, ta.batch)
        if pair not in seen:
            seen.add(pair)
            assigned_course_batches.append({'course': ta.course, 'batch': ta.batch})

    # Optional query parameters
    selected_course_id = request.GET.get('course_id')
    selected_batch_id = request.GET.get('batch_id')
    selected_lc_id = request.GET.get('live_class_id')
    action = request.GET.get('action')

    live_classes = LiveClass.objects.filter(teacher=teacher).order_by('-scheduled_at')
    if selected_course_id and selected_batch_id:
        live_classes = live_classes.filter(course_id=selected_course_id, batch_id=selected_batch_id)

    # AJAX endpoint to load student list for selected Course & Batch
    if is_ajax(request) and action == 'load_students':
        c_id = selected_course_id
        b_id = selected_batch_id
        lc_id = selected_lc_id
        if not c_id or not b_id or not lc_id:
            return JsonResponse({'success': False, 'error': 'Please select Course, Batch, and Live Class.'})
        
        students = StudentProfile.objects.filter(course_id=c_id, batch_id=b_id).select_related('user')
        
        # Check existing attendance records
        existing_att = {}
        lc = get_object_or_404(LiveClass, id=lc_id)
        for att in Attendance.objects.filter(course_id=c_id, batch_id=b_id, live_class=lc):
            existing_att[att.student_id] = att.status

        student_list = []
        for s in students:
            status = existing_att.get(s.id, 'PRESENT')
            student_list.append({
                'id': s.id,
                'name': s.user.get_full_name() or s.user.username,
                'email': s.user.email,
                'is_present': status == 'PRESENT'
            })

        return JsonResponse({'success': True, 'students': student_list})

    # POST submit / edit attendance sheet
    if request.method == 'POST':
        c_id = request.POST.get('course_id')
        b_id = request.POST.get('batch_id')
        lc_id = request.POST.get('live_class_id')

        if not c_id or not b_id or not lc_id:
            msg = "Please select Course, Batch, and Live Class."
            if is_ajax(request):
                return JsonResponse({'success': False, 'error': msg})
            messages.error(request, msg)
            return redirect('teacher_attendance_sheet')

        course = get_object_or_404(Course, id=c_id)
        batch = get_object_or_404(Batch, id=b_id)
        lc = get_object_or_404(LiveClass, id=lc_id)
        lc.status = LiveClass.Status.COMPLETED
        lc.save()
        
        students = StudentProfile.objects.filter(course=course, batch=batch)

        for student in students:
            is_present = request.POST.get(f'student_{student.id}') == 'PRESENT'
            status = Attendance.Status.PRESENT if is_present else Attendance.Status.ABSENT

            att_obj, created = Attendance.objects.get_or_create(
                student=student,
                live_class=lc,
                defaults={'status': status, 'course': course, 'batch': batch, 'date': lc.scheduled_at.date()}
            )
            if not created:
                att_obj.status = status
                att_obj.save()

        msg = f"Attendance sheet for {course.name} Batch {batch.name} saved successfully."
        if is_ajax(request):
            return JsonResponse({'success': True, 'message': msg})
        messages.success(request, msg)
        return redirect('teacher_live_classes')

    context = {
        'assigned_course_batches': assigned_course_batches,
        'live_classes': live_classes,
        'selected_course_id': selected_course_id,
        'selected_batch_id': selected_batch_id,
        'selected_lc_id': selected_lc_id,
    }
    return render(request, 'teacher/attendance_sheet.html', context)
