from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Avg, Q

from core.models import (
    User, StudentProfile, LiveClass, Assignment, AssignmentSubmission,
    Exam, ExamQuestion, ExamSubmission, ExamAnswer, TeacherReview, Attendance,
    RecordedVideo, Subject, get_student_ranking_metrics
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


def calculate_monthly_ss(student_profile, target_year, target_month):
    course = student_profile.course
    batch = student_profile.batch
    if not course or not batch:
        return 0.0

    # Daily Quiz average
    daily_quiz_avg = ExamSubmission.objects.filter(
        student=student_profile,
        exam__course=course,
        exam__batch=batch,
        exam__exam_type=Exam.ExamType.DAILY_QUICK,
        exam__scheduled_at__year=target_year,
        exam__scheduled_at__month=target_month,
        is_published=True
    ).aggregate(Avg('percentage'))['percentage__avg']

    # Day-4 and Day-7 Weekly Quizzes
    day_4_avg = ExamSubmission.objects.filter(
        student=student_profile,
        exam__course=course,
        exam__batch=batch,
        exam__exam_type=Exam.ExamType.WEEKLY_QUIZ,
        exam__weekly_subtype=Exam.WeeklySubtype.RECAP_4_DAY,
        exam__scheduled_at__year=target_year,
        exam__scheduled_at__month=target_month,
        is_published=True
    ).aggregate(Avg('percentage'))['percentage__avg']

    day_7_avg = ExamSubmission.objects.filter(
        student=student_profile,
        exam__course=course,
        exam__batch=batch,
        exam__exam_type=Exam.ExamType.WEEKLY_QUIZ,
        exam__weekly_subtype=Exam.WeeklySubtype.RECAP_7_DAY,
        exam__scheduled_at__year=target_year,
        exam__scheduled_at__month=target_month,
        is_published=True
    ).aggregate(Avg('percentage'))['percentage__avg']

    if day_4_avg is not None and day_7_avg is not None:
        weekly_quiz_avg = (float(day_4_avg) * 0.40) + (float(day_7_avg) * 0.60)
    elif day_4_avg is not None:
        weekly_quiz_avg = float(day_4_avg)
    elif day_7_avg is not None:
        weekly_quiz_avg = float(day_7_avg)
    else:
        weekly_quiz_avg = None

    # Monthly mock average
    monthly_mock_avg = ExamSubmission.objects.filter(
        student=student_profile,
        exam__course=course,
        exam__batch=batch,
        exam__exam_type=Exam.ExamType.MONTHLY_RECAP,
        exam__scheduled_at__year=target_year,
        exam__scheduled_at__month=target_month,
        is_published=True
    ).aggregate(Avg('percentage'))['percentage__avg']

    # Assignments average
    asgn_subs = AssignmentSubmission.objects.filter(
        student=student_profile,
        assignment__course=course,
        assignment__batch=batch,
        assignment__due_date__year=target_year,
        assignment__due_date__month=target_month,
        is_published=True
    ).select_related('assignment')
    
    asgn_perc_sum = 0.0
    asgn_count = 0
    for sub in asgn_subs:
        if sub.assignment.total_marks > 0 and sub.obtained_marks is not None:
            asgn_perc_sum += (sub.obtained_marks / sub.assignment.total_marks) * 100.0
            asgn_count += 1
    asgn_avg = (asgn_perc_sum / asgn_count) if asgn_count > 0 else None

    # Attendance % based on COMPLETED live classes
    total_live_classes = LiveClass.objects.filter(
        course=course, 
        batch=batch, 
        status=LiveClass.Status.COMPLETED,
        scheduled_at__year=target_year,
        scheduled_at__month=target_month
    ).count()
    present_att = Attendance.objects.filter(
        student=student_profile,
        status=Attendance.Status.PRESENT,
        live_class__course=course,
        live_class__batch=batch,
        live_class__status=LiveClass.Status.COMPLETED,
        live_class__scheduled_at__year=target_year,
        live_class__scheduled_at__month=target_month
    ).count()
    att_perc = (present_att / total_live_classes * 100.0) if total_live_classes > 0 else 100.0

    total_marked_classes = Attendance.objects.filter(
        student=student_profile,
        live_class__course=course,
        live_class__batch=batch,
        live_class__status=LiveClass.Status.COMPLETED,
        live_class__scheduled_at__year=target_year,
        live_class__scheduled_at__month=target_month
    ).count()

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
    monthly_ss = sum((c[0] / total_weight) * c[1] for c in components) if total_weight > 0 else 0.0
    return monthly_ss


def calculate_lcs(student_profile):
    course = student_profile.course
    batch = student_profile.batch
    if not course or not batch:
        return 100.0

    # 1. Attendance Consistency
    total_live_classes = LiveClass.objects.filter(course=course, batch=batch, status=LiveClass.Status.COMPLETED).count()
    present_att = Attendance.objects.filter(
        student=student_profile,
        status=Attendance.Status.PRESENT,
        live_class__course=course,
        live_class__batch=batch,
        live_class__status=LiveClass.Status.COMPLETED
    ).count()
    att_consistency = (present_att / total_live_classes * 100.0) if total_live_classes > 0 else 100.0

    # 2. Homework Consistency
    total_assignments = Assignment.objects.filter(course=course, batch=batch).count()
    submitted_assignments = AssignmentSubmission.objects.filter(
        student=student_profile,
        assignment__course=course,
        assignment__batch=batch,
        status__in=[AssignmentSubmission.Status.SUBMITTED, AssignmentSubmission.Status.EVALUATED]
    ).count()
    hw_consistency = (submitted_assignments / total_assignments * 100.0) if total_assignments > 0 else 100.0

    # 3. Quiz Participation
    total_daily_quizzes = Exam.objects.filter(course=course, batch=batch, exam_type=Exam.ExamType.DAILY_QUICK).count()
    submitted_daily_quizzes = ExamSubmission.objects.filter(
        student=student_profile,
        exam__course=course,
        exam__batch=batch,
        exam__exam_type=Exam.ExamType.DAILY_QUICK,
        status__in=[ExamSubmission.Status.SUBMITTED, ExamSubmission.Status.EVALUATED]
    ).count()
    quiz_participation = (submitted_daily_quizzes / total_daily_quizzes * 100.0) if total_daily_quizzes > 0 else 100.0

    # 4. Revision Completion
    total_weekly_quizzes = Exam.objects.filter(course=course, batch=batch, exam_type=Exam.ExamType.WEEKLY_QUIZ).count()
    submitted_weekly_quizzes = ExamSubmission.objects.filter(
        student=student_profile,
        exam__course=course,
        exam__batch=batch,
        exam__exam_type=Exam.ExamType.WEEKLY_QUIZ,
        status__in=[ExamSubmission.Status.SUBMITTED, ExamSubmission.Status.EVALUATED]
    ).count()
    revision_completion = (submitted_weekly_quizzes / total_weekly_quizzes * 100.0) if total_weekly_quizzes > 0 else 100.0

    # 5. On-time Submission
    total_subs = 0
    on_time_subs = 0

    hw_subs = AssignmentSubmission.objects.filter(
        student=student_profile,
        assignment__course=course,
        assignment__batch=batch,
        status__in=[AssignmentSubmission.Status.SUBMITTED, AssignmentSubmission.Status.EVALUATED]
    ).select_related('assignment')
    for hs in hw_subs:
        total_subs += 1
        if hs.submitted_at <= hs.assignment.due_date:
            on_time_subs += 1

    exam_subs = ExamSubmission.objects.filter(
        student=student_profile,
        exam__course=course,
        exam__batch=batch,
        status__in=[ExamSubmission.Status.SUBMITTED, ExamSubmission.Status.EVALUATED]
    ).select_related('exam')
    for es in exam_subs:
        total_subs += 1
        if es.submitted_at <= es.exam.scheduled_at:
            on_time_subs += 1

    on_time_submission = (on_time_subs / total_subs * 100.0) if total_subs > 0 else 100.0

    lcs = (
        att_consistency * 0.30 +
        hw_consistency * 0.25 +
        quiz_participation * 0.20 +
        revision_completion * 0.15 +
        on_time_submission * 0.10
    )
    return round(lcs, 1)


@student_required
def student_dashboard(request):
    student_profile = get_object_or_404(StudentProfile, user=request.user)
    course = student_profile.course
    batch = student_profile.batch

    now = timezone.now()
    current_year, current_month = now.year, now.month

    # Summary cards count & details
    upcoming_live_classes = LiveClass.objects.filter(
        course=course, 
        batch=batch, 
        status__in=[LiveClass.Status.SCHEDULED, LiveClass.Status.IN_PROGRESS]
    ).order_by('scheduled_at')[:3] if (course and batch) else []
    
    recorded_videos_count = RecordedVideo.objects.filter(course=course).count() if course else 0
    assignments_count = Assignment.objects.filter(course=course, batch=batch).count() if (course and batch) else 0
    exams_count = Exam.objects.filter(course=course, batch=batch).count() if (course and batch) else 0

    # Overall performance and Ranking
    ranking_metrics = get_student_ranking_metrics(student_profile)
    overall_performance = ranking_metrics.get('overall_score', 0.0)  # SS
    total_average_score = ranking_metrics.get('academic_avg', 0.0)    # Unweighted Academic Average

    # Calculate LGS
    prev_year, prev_month = (current_year - 1, 12) if current_month == 1 else (current_year, current_month - 1)
    current_month_ss = calculate_monthly_ss(student_profile, current_year, current_month)
    previous_month_ss = calculate_monthly_ss(student_profile, prev_year, prev_month)
    if previous_month_ss > 0:
        lgs = round(current_month_ss - previous_month_ss, 1)
        lgs_str = f"+{lgs}%" if lgs >= 0 else f"{lgs}%"
    else:
        lgs_str = "N/A"

    # Learning Consistency Score
    lcs = calculate_lcs(student_profile)

    # Overall Status Mapping
    if overall_performance >= 90:
        overall_status = "Excellent"
    elif overall_performance >= 80:
        overall_status = "Good"
    elif overall_performance >= 70:
        overall_status = "Average"
    elif overall_performance >= 60:
        overall_status = "Needs Improvement"
    elif overall_performance >= 40:
        overall_status = "Recovery Required"
    else:
        overall_status = "Danger"

    # Calculate Subject Averages and Weak Subjects
    subject_averages = {}
    weak_subjects = []
    if course:
        subjects_in_course = Subject.objects.filter(
            Q(teacher_assignments__course=course) |
            Q(assignments__course=course) |
            Q(exams__course=course)
        ).distinct()

        for subj in subjects_in_course:
            # Daily Quiz average
            daily_quiz_avg = ExamSubmission.objects.filter(
                student=student_profile,
                exam__subject=subj,
                exam__exam_type=Exam.ExamType.DAILY_QUICK,
                is_published=True
            ).aggregate(Avg('percentage'))['percentage__avg']

            # Weekly Quiz average
            day_4_avg = ExamSubmission.objects.filter(
                student=student_profile,
                exam__subject=subj,
                exam__exam_type=Exam.ExamType.WEEKLY_QUIZ,
                exam__weekly_subtype=Exam.WeeklySubtype.RECAP_4_DAY,
                is_published=True
            ).aggregate(Avg('percentage'))['percentage__avg']

            day_7_avg = ExamSubmission.objects.filter(
                student=student_profile,
                exam__subject=subj,
                exam__exam_type=Exam.ExamType.WEEKLY_QUIZ,
                exam__weekly_subtype=Exam.WeeklySubtype.RECAP_7_DAY,
                is_published=True
            ).aggregate(Avg('percentage'))['percentage__avg']

            if day_4_avg is not None and day_7_avg is not None:
                weekly_quiz_avg = (float(day_4_avg) * 0.40) + (float(day_7_avg) * 0.60)
            elif day_4_avg is not None:
                weekly_quiz_avg = float(day_4_avg)
            elif day_7_avg is not None:
                weekly_quiz_avg = float(day_7_avg)
            else:
                weekly_quiz_avg = None

            # Monthly Mock average
            monthly_mock_avg = ExamSubmission.objects.filter(
                student=student_profile,
                exam__subject=subj,
                exam__exam_type=Exam.ExamType.MONTHLY_RECAP,
                is_published=True
            ).aggregate(Avg('percentage'))['percentage__avg']

            # Assignments average
            asgn_subs = AssignmentSubmission.objects.filter(
                student=student_profile,
                assignment__subject=subj,
                is_published=True
            )
            asgn_perc_sum = 0.0
            asgn_count = 0
            for sub in asgn_subs:
                if sub.assignment.total_marks > 0 and sub.obtained_marks is not None:
                    asgn_perc_sum += (sub.obtained_marks / sub.assignment.total_marks) * 100.0
                    asgn_count += 1
            asgn_avg = (asgn_perc_sum / asgn_count) if asgn_count > 0 else None

            # Calculate Subject Performance (Homework: 20%, Daily Quiz: 25%, Weekly Quiz: 25%, Monthly Mock: 30%)
            # Scaled to sum to 100% based on available components
            components = []
            if asgn_avg is not None:
                components.append((20.0, float(asgn_avg)))
            if daily_quiz_avg is not None:
                components.append((25.0, float(daily_quiz_avg)))
            if weekly_quiz_avg is not None:
                components.append((25.0, float(weekly_quiz_avg)))
            if monthly_mock_avg is not None:
                components.append((30.0, float(monthly_mock_avg)))

            total_weight = sum(c[0] for c in components)
            if total_weight > 0:
                subj_avg = sum((c[0] / total_weight) * c[1] for c in components)
                subject_averages[subj.name] = round(subj_avg, 1)
                if subj_avg < 50.0:
                    weak_subjects.append(subj.name)
            else:
                # Subject linked but no marks recorded yet
                subject_averages[subj.name] = 0.0

    # Build graph context
    graph_labels = []
    graph_data = []
    if course and batch:
        submissions = ExamSubmission.objects.filter(
            student=student_profile,
            exam__course=course,
            exam__batch=batch,
            exam__scheduled_at__year=current_year,
            exam__scheduled_at__month=current_month,
            is_published=True
        ).order_by('exam__scheduled_at')

        for s in submissions:
            graph_labels.append(s.exam.scheduled_at.strftime('%m/%d'))
            graph_data.append(s.percentage)

    # Pie Chart Data: Subject Averages
    pie_labels = list(subject_averages.keys())
    pie_data = list(subject_averages.values())

    # Attendance Bar Chart (last 7 live classes)
    att_labels = []
    att_data = []
    att_tooltips = []
    dashboard_attendance = []
    if course and batch:
        past_classes = LiveClass.objects.filter(course=course, batch=batch, scheduled_at__lte=now).order_by('-scheduled_at')[:7]
        past_classes = list(reversed(past_classes))
        for lc in past_classes:
            att = Attendance.objects.filter(student=student_profile, course=course, batch=batch, live_class=lc).first()
            if not att:
                att = Attendance.objects.filter(student=student_profile, course=course, batch=batch, date=lc.scheduled_at.date()).first()
            
            val = 1 if (att and att.status == Attendance.Status.PRESENT) else 0
            att_data.append(val)
            att_labels.append(lc.scheduled_at.strftime('%m/%d'))
            att_tooltips.append(f"Class: {lc.course.name} | Batch: {lc.batch.name} | Topic: {lc.title}")
            
            status_str = "Present" if val == 1 else "Absent"
            dashboard_attendance.append({
                'class_name': lc.course.name,
                'batch_name': lc.batch.name,
                'subject_title': lc.title,
                'date': lc.scheduled_at.strftime('%Y-%m-%d'),
                'status': status_str
            })

    # Numerator / denominator counts for Stats card
    total_daily_quizzes = 0
    submitted_daily_quizzes = 0
    total_weekly_quizzes = 0
    submitted_weekly_quizzes = 0
    total_monthly_quizzes = 0
    submitted_monthly_quizzes = 0
    total_assignments_val = 0
    submitted_assignments_val = 0

    if course and batch:
        total_daily_quizzes = Exam.objects.filter(course=course, batch=batch, exam_type=Exam.ExamType.DAILY_QUICK).count()
        submitted_daily_quizzes = ExamSubmission.objects.filter(
            student=student_profile,
            exam__course=course,
            exam__batch=batch,
            exam__exam_type=Exam.ExamType.DAILY_QUICK,
            status__in=[ExamSubmission.Status.SUBMITTED, ExamSubmission.Status.EVALUATED]
        ).count()

        total_weekly_quizzes = Exam.objects.filter(course=course, batch=batch, exam_type=Exam.ExamType.WEEKLY_QUIZ).count()
        submitted_weekly_quizzes = ExamSubmission.objects.filter(
            student=student_profile,
            exam__course=course,
            exam__batch=batch,
            exam__exam_type=Exam.ExamType.WEEKLY_QUIZ,
            status__in=[ExamSubmission.Status.SUBMITTED, ExamSubmission.Status.EVALUATED]
        ).count()

        total_monthly_quizzes = Exam.objects.filter(course=course, batch=batch, exam_type=Exam.ExamType.MONTHLY_RECAP).count()
        submitted_monthly_quizzes = ExamSubmission.objects.filter(
            student=student_profile,
            exam__course=course,
            exam__batch=batch,
            exam__exam_type=Exam.ExamType.MONTHLY_RECAP,
            status__in=[ExamSubmission.Status.SUBMITTED, ExamSubmission.Status.EVALUATED]
        ).count()

        total_assignments_val = Assignment.objects.filter(course=course, batch=batch).count()
        submitted_assignments_val = AssignmentSubmission.objects.filter(
            student=student_profile,
            assignment__course=course,
            assignment__batch=batch,
            status__in=[AssignmentSubmission.Status.SUBMITTED, AssignmentSubmission.Status.EVALUATED]
        ).count()

    context = {
        'student_profile': student_profile,
        'upcoming_live_classes': upcoming_live_classes,
        'recorded_videos_count': recorded_videos_count,
        'assignments_count': assignments_count,
        'exams_count': exams_count,
        'ranking_metrics': ranking_metrics,
        'overall_performance': overall_performance,
        'total_average_score': total_average_score,
        'weak_subjects': weak_subjects,
        'lcs': lcs,
        'lgs_str': lgs_str,
        'overall_status': overall_status,
        'graph_labels': graph_labels,
        'graph_data': graph_data,
        'pie_labels': pie_labels,
        'pie_data': pie_data,
        'att_labels': att_labels,
        'att_data': att_data,
        'subject_averages': subject_averages,
        'total_daily_quizzes': total_daily_quizzes,
        'submitted_daily_quizzes': submitted_daily_quizzes,
        'total_weekly_quizzes': total_weekly_quizzes,
        'submitted_weekly_quizzes': submitted_weekly_quizzes,
        'total_monthly_quizzes': total_monthly_quizzes,
        'submitted_monthly_quizzes': submitted_monthly_quizzes,
        'total_assignments_val': total_assignments_val,
        'submitted_assignments_val': submitted_assignments_val,
        'dashboard_attendance': dashboard_attendance,
        'att_tooltips': att_tooltips,
    }
    return render(request, 'student/dashboard.html', context)


@student_required
def student_live_classes(request):
    student_profile = get_object_or_404(StudentProfile, user=request.user)
    course = student_profile.course
    batch = student_profile.batch

    upcoming_live_classes = LiveClass.objects.filter(
        course=course, 
        batch=batch, 
        status__in=[LiveClass.Status.SCHEDULED, LiveClass.Status.IN_PROGRESS]
    ).order_by('scheduled_at') if (course and batch) else []

    # Completed live classes list
    completed_classes_list = []
    if course and batch:
        completed_classes = LiveClass.objects.filter(
            course=course, 
            batch=batch, 
            status=LiveClass.Status.COMPLETED
        ).order_by('-scheduled_at')
        for lc in completed_classes:
            att = Attendance.objects.filter(student=student_profile, course=course, batch=batch, live_class=lc).first()
            if not att:
                att = Attendance.objects.filter(student=student_profile, course=course, batch=batch, date=lc.scheduled_at.date()).first()
            
            status = 'Attended' if (att and att.status == Attendance.Status.PRESENT) else 'Absent'
            completed_classes_list.append({
                'obj': lc,
                'status': status,
            })

    context = {
        'student_profile': student_profile,
        'upcoming_live_classes': upcoming_live_classes,
        'live_classes': completed_classes_list,
    }
    return render(request, 'student/live_classes.html', context)


@student_required
def student_recorded_classes(request):
    student_profile = get_object_or_404(StudentProfile, user=request.user)
    course = student_profile.course

    recorded_videos = RecordedVideo.objects.filter(course=course).select_related('subject').order_by('subject__name', '-created_at') if course else []

    # Group recorded videos by subject
    subjects_dict = {}
    uncategorized_videos = []
    
    for v in recorded_videos:
        if v.subject:
            if v.subject not in subjects_dict:
                subjects_dict[v.subject] = []
            subjects_dict[v.subject].append(v)
        else:
            uncategorized_videos.append(v)
            
    grouped_videos = []
    sorted_subjects = sorted(subjects_dict.keys(), key=lambda s: s.name)
    for subj in sorted_subjects:
        grouped_videos.append({
            'subject': subj,
            'videos': subjects_dict[subj]
        })
    if uncategorized_videos:
        grouped_videos.append({
            'subject': None,
            'videos': uncategorized_videos
        })

    context = {
        'student_profile': student_profile,
        'grouped_videos': grouped_videos,
    }
    return render(request, 'student/recorded_classes.html', context)


@student_required
def student_assignments(request):
    student_profile = get_object_or_404(StudentProfile, user=request.user)
    course = student_profile.course
    batch = student_profile.batch

    unattempted = []
    attempted = []

    if course and batch:
        assignments = Assignment.objects.filter(course=course, batch=batch)
        for a in assignments:
            sub = AssignmentSubmission.objects.filter(assignment=a, student=student_profile).first()
            is_submitted = sub and sub.status in [AssignmentSubmission.Status.SUBMITTED, AssignmentSubmission.Status.EVALUATED]
            
            item = {
                'obj': a,
                'sub': sub,
                'status': sub.status if sub else 'PENDING',
                'is_submitted': is_submitted,
                'is_over': timezone.now() > a.due_date,
            }
            if not is_submitted:
                unattempted.append(item)
            else:
                attempted.append(item)

        # Sort unattempted by due date ascending (nearest first)
        unattempted.sort(key=lambda x: x['obj'].due_date)
        # Sort attempted by due date descending (latest first)
        attempted.sort(key=lambda x: x['obj'].due_date, reverse=True)

    sorted_assignments = unattempted + attempted

    context = {
        'student_profile': student_profile,
        'assignments': sorted_assignments,
    }
    return render(request, 'student/assignments.html', context)


@student_required
def student_exams(request):
    student_profile = get_object_or_404(StudentProfile, user=request.user)
    course = student_profile.course
    batch = student_profile.batch

    daily_list = []
    weekly_list = []
    monthly_list = []

    if course and batch:
        now = timezone.now()
        # Daily Quick Exams
        daily_exams = Exam.objects.filter(course=course, batch=batch, exam_type=Exam.ExamType.DAILY_QUICK).order_by('-scheduled_at')
        for e in daily_exams:
            sub = ExamSubmission.objects.filter(exam=e, student=student_profile).first()
            daily_list.append({
                'obj': e,
                'sub': sub,
                'status': sub.status if sub else 'PENDING',
                'is_over': now > e.scheduled_at,
            })

        # Weekly Quiz Exams
        weekly_exams = Exam.objects.filter(course=course, batch=batch, exam_type=Exam.ExamType.WEEKLY_QUIZ).order_by('-scheduled_at')
        for e in weekly_exams:
            sub = ExamSubmission.objects.filter(exam=e, student=student_profile).first()
            weekly_list.append({
                'obj': e,
                'sub': sub,
                'status': sub.status if sub else 'PENDING',
                'is_over': now > e.scheduled_at,
            })

        # Monthly Recap Exams
        monthly_exams = Exam.objects.filter(course=course, batch=batch, exam_type=Exam.ExamType.MONTHLY_RECAP).order_by('-scheduled_at')
        for e in monthly_exams:
            sub = ExamSubmission.objects.filter(exam=e, student=student_profile).first()
            monthly_list.append({
                'obj': e,
                'sub': sub,
                'status': sub.status if sub else 'PENDING',
                'is_over': now > e.scheduled_at,
            })

    context = {
        'student_profile': student_profile,
        'daily_exams': daily_list,
        'weekly_exams': weekly_list,
        'monthly_exams': monthly_list,
    }
    return render(request, 'student/exams.html', context)


@student_required
def take_exam(request, exam_id):
    student_profile = get_object_or_404(StudentProfile, user=request.user)
    exam = get_object_or_404(Exam, id=exam_id, course=student_profile.course, batch=student_profile.batch)

    if timezone.now() > exam.scheduled_at:
        messages.error(request, "The deadline for this exam has passed.")
        return redirect('student_exams')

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
            # Weekly Recap and Monthly Recap submissions require teacher review for file uploads/grading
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
    assignment = get_object_or_404(Assignment, id=assignment_id, course=student_profile.course, batch=student_profile.batch)

    if timezone.now() > assignment.due_date:
        msg = "The submission deadline for this assignment has passed."
        if is_ajax(request):
            return JsonResponse({'success': False, 'error': msg})
        messages.error(request, msg)
        return redirect('student_assignments')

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
    course = student_profile.course
    batch = student_profile.batch

    # Find teachers student interacted with
    teacher_ids = list(User.objects.filter(
        role=User.Role.TEACHER,
        teacher_assignments__course=course,
        teacher_assignments__batch=batch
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
