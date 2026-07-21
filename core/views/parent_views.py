from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
import datetime

from core.models import (
    User, ParentProfile, StudentProfile, LiveClass, Assignment,
    AssignmentSubmission, Exam, ExamSubmission, Attendance,
    RecordedPlaylist, StudentRecordedPlaylist, get_student_ranking_metrics
)

def parent_required(view_func):
    @login_required
    def _wrapped(request, *args, **kwargs):
        if request.user.role != User.Role.PARENT and not request.user.is_superuser:
            messages.error(request, "Access denied. Parent privileges required.")
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return _wrapped

@parent_required
def parent_dashboard(request):
    parent_profile = get_object_or_404(ParentProfile, user=request.user)
    children = parent_profile.children.select_related('user', 'class_batch').all()

    # Selected child parameter or default to first child
    selected_child_id = request.GET.get('child_id')
    selected_child = None

    if selected_child_id and children.filter(id=selected_child_id).exists():
        selected_child = children.get(id=selected_child_id)
    elif children.exists():
        selected_child = children.first()

    now = timezone.now()
    current_year, current_month = now.year, now.month

    next_live_class = None
    next_exam = None
    next_assignment = None
    graph_labels = []
    graph_data = []
    items = []
    attendance_records = []
    ranking_metrics = {'rank': '-', 'overall_score': 0.0, 'attendance_perc': 100.0, 'rank_score': 0.0, 'total_students': 0}
    assigned_playlists = []

    if selected_child:
        cb = selected_child.class_batch
        ranking_metrics = get_student_ranking_metrics(selected_child)
        assigned_playlists = [sp.playlist for sp in selected_child.assigned_playlists.select_related('playlist').prefetch_related('playlist__videos').all()]

        next_live_class = LiveClass.objects.filter(class_batch=cb, scheduled_at__gte=now).order_by('scheduled_at').first() if cb else None
        next_exam = Exam.objects.filter(class_batch=cb, scheduled_at__gte=now).order_by('scheduled_at').first() if cb else None
        next_assignment = Assignment.objects.filter(class_batch=cb, due_date__gte=now).order_by('due_date').first() if cb else None

        # Performance Graph Data (Current Month)
        exam_subs = ExamSubmission.objects.filter(
            student=selected_child,
            submitted_at__year=current_year,
            submitted_at__month=current_month,
            is_published=True
        ).order_by('submitted_at')

        graph_labels = [es.exam.title[:15] for es in exam_subs]
        graph_data = [es.percentage for es in exam_subs]

        # Last 7 Days Attendance Tracker
        today = timezone.now().date()
        for i in range(7):
            day_date = today - datetime.timedelta(days=i)
            att = Attendance.objects.filter(student=selected_child, date=day_date).first()
            status = att.status if att else ('ABSENT' if day_date.weekday() < 5 else 'HOLIDAY')
            attendance_records.append({
                'date': day_date,
                'status': status
            })

        if cb:
            # Combined Table Items for Selected Child
            live_classes = LiveClass.objects.filter(class_batch=cb).order_by('-scheduled_at')
            for lc in live_classes:
                att = Attendance.objects.filter(student=selected_child, date=lc.scheduled_at.date()).first()
                status = 'Attended' if (att and att.status == Attendance.Status.PRESENT) else 'Absent' if (lc.scheduled_at < now) else 'Scheduled'
                items.append({
                    'type': 'Live Class',
                    'name': lc.title,
                    'datetime': lc.scheduled_at,
                    'status': status,
                    'obj': lc,
                })

            assignments = Assignment.objects.filter(class_batch=cb).order_by('-due_date')
            for a in assignments:
                sub = AssignmentSubmission.objects.filter(assignment=a, student=selected_child).first()
                status = sub.status if sub else 'PENDING'
                items.append({
                    'type': 'Assignment',
                    'name': a.title,
                    'datetime': a.due_date,
                    'status': status,
                    'obj': a,
                    'sub': sub,
                })

            exams = Exam.objects.filter(class_batch=cb).order_by('-scheduled_at')
            for e in exams:
                sub = ExamSubmission.objects.filter(exam=e, student=selected_child).first()
                status = sub.status if sub else 'PENDING'
                items.append({
                    'type': 'Exam',
                    'name': e.title,
                    'datetime': e.scheduled_at,
                    'status': status,
                    'obj': e,
                    'sub': sub,
                })

            items.sort(key=lambda x: x['datetime'], reverse=True)

    context = {
        'parent_profile': parent_profile,
        'children': children,
        'selected_child': selected_child,
        'next_live_class': next_live_class,
        'next_exam': next_exam,
        'next_assignment': next_assignment,
        'graph_labels': graph_labels,
        'graph_data': graph_data,
        'attendance_records': attendance_records,
        'items': items,
        'ranking_metrics': ranking_metrics,
        'assigned_playlists': assigned_playlists,
    }
    return render(request, 'parent/dashboard.html', context)
