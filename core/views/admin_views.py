from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Avg, Count, Q
from django.utils import timezone
import datetime

from core.models import (
    User, Course, Batch, Subject, TeacherAssignment,
    StudentProfile, LiveClass, Assignment,
    Exam, ExamSubmission, RecordedVideo
)

def admin_required(view_func):
    @login_required
    def _wrapped(request, *args, **kwargs):
        if request.user.role != User.Role.ADMIN and not request.user.is_superuser:
            messages.error(request, "Access denied. Admin privileges required.")
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return _wrapped

def is_ajax(request):
    return request.headers.get('x-requested-with') == 'XMLHttpRequest' or request.content_type == 'application/json'

@admin_required
def admin_dashboard(request):
    selected_month_str = request.GET.get('month', timezone.now().strftime('%Y-%m'))
    try:
        year, month = map(int, selected_month_str.split('-'))
    except ValueError:
        now = timezone.now()
        year, month = now.year, now.month
        selected_month_str = now.strftime('%Y-%m')

    total_classes = Course.objects.count()
    total_batches = Batch.objects.count()
    total_assignments = Assignment.objects.filter(created_at__year=year, created_at__month=month).count()
    total_exams = Exam.objects.filter(created_at__year=year, created_at__month=month).count()
    total_teachers = User.objects.filter(role=User.Role.TEACHER).count()
    total_students = User.objects.filter(role=User.Role.STUDENT).count()
    pending_approvals = User.objects.filter(is_approved=False).count()

    # Engagement: overall average exam score by course/batch pairs that have students
    active_pairs = StudentProfile.objects.exclude(course=None).exclude(batch=None).values('course', 'batch').distinct()
    engagement_labels = []
    engagement_data = []

    for pair in active_pairs:
        c = Course.objects.get(id=pair['course'])
        b = Batch.objects.get(id=pair['batch'])
        avg_score = ExamSubmission.objects.filter(
            exam__course=c,
            exam__batch=b,
            submitted_at__year=year,
            submitted_at__month=month
        ).aggregate(Avg('percentage'))['percentage__avg'] or 0
        engagement_labels.append(f"{c.name} {b.name}")
        engagement_data.append(round(avg_score, 1))

    courses = Course.objects.all()
    class_stats_labels = [c.name for c in courses]
    class_stats_data = []
    for c in courses:
        avg_perc = ExamSubmission.objects.filter(exam__course=c).aggregate(Avg('percentage'))['percentage__avg'] or 0
        class_stats_data.append(round(avg_perc, 1))

    batches = Batch.objects.all()
    batch_stats_labels = [b.name for b in batches]
    batch_stats_data = []
    for b in batches:
        avg_perc = ExamSubmission.objects.filter(exam__batch=b).aggregate(Avg('percentage'))['percentage__avg'] or 0
        batch_stats_data.append(round(avg_perc, 1))

    current_date = timezone.now().date()
    month_options = []
    for i in range(6):
        d = (current_date.replace(day=1) - datetime.timedelta(days=i*28)).replace(day=1)
        val = d.strftime('%Y-%m')
        name = d.strftime('%B %Y')
        month_options.append({'value': val, 'name': name})

    context = {
        'selected_month': selected_month_str,
        'month_options': month_options,
        'total_classes': total_classes,
        'total_batches': total_batches,
        'total_assignments': total_assignments,
        'total_exams': total_exams,
        'total_teachers': total_teachers,
        'total_students': total_students,
        'pending_approvals': pending_approvals,
        'engagement_labels': engagement_labels,
        'engagement_data': engagement_data,
        'class_stats_labels': class_stats_labels,
        'class_stats_data': class_stats_data,
        'batch_stats_labels': batch_stats_labels,
        'batch_stats_data': batch_stats_data,
    }
    return render(request, 'admin/dashboard.html', context)


@admin_required
def admin_users(request):
    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'approve':
            user_id = request.POST.get('user_id')
            batch_id = request.POST.get('batch_id')
            u = get_object_or_404(User, id=user_id)
            u.is_approved = True
            u.save()

            if u.role == User.Role.STUDENT and batch_id:
                sp = get_object_or_404(StudentProfile, user=u)
                sp.batch = get_object_or_404(Batch, id=batch_id)
                sp.save()

            msg = f"User {u.get_full_name() or u.username} approved successfully."
            if is_ajax(request):
                return JsonResponse({'success': True, 'message': msg})
            messages.success(request, msg)

        elif action == 'create_teacher':
            name = request.POST.get('name', '').strip()
            email = request.POST.get('email', '').strip().lower()
            password = request.POST.get('password', '')
            phone = request.POST.get('phone', '').strip()

            if not email or not phone:
                msg = "Email and Phone number are mandatory for teachers."
                if is_ajax(request):
                    return JsonResponse({'success': False, 'error': msg})
                messages.error(request, msg)
            elif User.objects.filter(email__iexact=email).exists():
                msg = "A user with this email already exists."
                if is_ajax(request):
                    return JsonResponse({'success': False, 'error': msg})
                messages.error(request, msg)
            else:
                username = email.split('@')[0]
                first_name = name.split(' ')[0]
                last_name = ' '.join(name.split(' ')[1:]) if ' ' in name else ''
                u = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                    phone=phone,
                    role=User.Role.TEACHER,
                    is_approved=True
                )
                msg = f"Teacher account created for {u.get_full_name()}."
                if is_ajax(request):
                    return JsonResponse({'success': True, 'message': msg})
                messages.success(request, msg)

        elif action == 'edit_user':
            user_id = request.POST.get('user_id')
            u = get_object_or_404(User, id=user_id)
            name = request.POST.get('name', '').strip()
            username = request.POST.get('username', '').strip()
            email = request.POST.get('email', '').strip().lower()
            phone = request.POST.get('phone', '').strip()
            role = request.POST.get('role', '').strip()
            is_approved = request.POST.get('is_approved') == 'true'

            if role in [User.Role.STUDENT, User.Role.TEACHER] and not phone:
                msg = "Phone number is mandatory for students and teachers."
                if is_ajax(request):
                    return JsonResponse({'success': False, 'error': msg})
                messages.error(request, msg)
            elif role in [User.Role.STUDENT, User.Role.TEACHER] and not email:
                msg = "Email is mandatory for students and teachers."
                if is_ajax(request):
                    return JsonResponse({'success': False, 'error': msg})
                messages.error(request, msg)
            else:
                if User.objects.filter(email__iexact=email).exclude(id=u.id).exists():
                    msg = "A user with this email already exists."
                    if is_ajax(request):
                        return JsonResponse({'success': False, 'error': msg})
                    messages.error(request, msg)
                elif User.objects.filter(username__iexact=username).exclude(id=u.id).exists():
                    msg = "A user with this username already exists."
                    if is_ajax(request):
                        return JsonResponse({'success': False, 'error': msg})
                    messages.error(request, msg)
                else:
                    if name:
                        u.first_name = name.split(' ')[0]
                        u.last_name = ' '.join(name.split(' ')[1:]) if ' ' in name else ''
                    if username:
                        u.username = username
                    if email:
                        u.email = email
                    u.phone = phone
                    u.role = role
                    u.is_approved = is_approved
                    u.save()

                    if u.role == User.Role.STUDENT:
                        StudentProfile.objects.get_or_create(user=u)

                    msg = f"User {u.get_full_name() or u.username} updated."
                    if is_ajax(request):
                        return JsonResponse({'success': True, 'message': msg})
                    messages.success(request, msg)

        elif action == 'assign_student_class':
            student_id = request.POST.get('student_id')
            course_id = request.POST.get('course_id')
            batch_id = request.POST.get('batch_id')
            student = get_object_or_404(StudentProfile, id=student_id)
            
            if course_id:
                student.course = get_object_or_404(Course, id=course_id)
            else:
                student.course = None
                
            if batch_id:
                student.batch = get_object_or_404(Batch, id=batch_id)
            else:
                student.batch = None
                
            student.save()
            msg = "Student course and batch assignment updated."
            if is_ajax(request):
                return JsonResponse({'success': True, 'message': msg})
            messages.success(request, msg)

        elif action == 'delete_user':
            user_id = request.POST.get('user_id')
            u = get_object_or_404(User, id=user_id)
            name = u.get_full_name() or u.username
            u.delete()
            msg = f"User {name} deleted."
            if is_ajax(request):
                return JsonResponse({'success': True, 'message': msg})
            messages.success(request, msg)

        return redirect('admin_users')

    search_query = request.GET.get('q', '').strip()

    teachers = User.objects.filter(role=User.Role.TEACHER).prefetch_related('teacher_assignments__batch')
    students = StudentProfile.objects.select_related('user', 'course', 'batch').all()
    pending_users = User.objects.filter(is_approved=False).prefetch_related('student_profile__course')

    if search_query:
        teachers = teachers.filter(Q(email__icontains=search_query) | Q(phone__icontains=search_query))
        students = students.filter(Q(user__email__icontains=search_query) | Q(user__phone__icontains=search_query))
        pending_users = pending_users.filter(Q(email__icontains=search_query) | Q(phone__icontains=search_query))

    courses = Course.objects.all()
    batches = Batch.objects.all()

    context = {
        'teachers': teachers,
        'students': students,
        'pending_users': pending_users,
        'courses': courses,
        'batches': batches,
    }
    return render(request, 'admin/users.html', context)


@admin_required
def admin_academics(request):
    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'create_class':
            name = request.POST.get('name', '').strip()
            if name:
                Course.objects.get_or_create(name=name)
                messages.success(request, f"Course '{name}' created.")

        elif action == 'edit_class':
            course_id = request.POST.get('id')
            name = request.POST.get('name', '').strip()
            c = get_object_or_404(Course, id=course_id)
            if name:
                c.name = name
                c.save()
                messages.success(request, f"Course updated to '{name}'.")

        elif action == 'create_batch':
            name = request.POST.get('name', '').strip()
            if name:
                Batch.objects.get_or_create(name=name)
                messages.success(request, f"Batch '{name}' created.")

        elif action == 'edit_batch':
            batch_id = request.POST.get('id')
            name = request.POST.get('name', '').strip()
            b = get_object_or_404(Batch, id=batch_id)
            if name:
                b.name = name
                b.save()
                messages.success(request, f"Batch updated to '{name}'.")

        elif action == 'create_subject':
            name = request.POST.get('name', '').strip()
            if name:
                Subject.objects.get_or_create(name=name)
                messages.success(request, f"Subject '{name}' created.")

        elif action == 'edit_subject':
            subject_id = request.POST.get('id')
            name = request.POST.get('name', '').strip()
            s = get_object_or_404(Subject, id=subject_id)
            if name:
                s.name = name
                s.save()
                messages.success(request, f"Subject updated to '{name}'.")

        elif action == 'assign_teacher':
            teacher_id = request.POST.get('teacher_id')
            course_id = request.POST.get('course_id')
            batch_id = request.POST.get('batch_id')
            subject_ids = request.POST.getlist('subject_ids')
            subject_id = request.POST.get('subject_id')
            
            teacher = get_object_or_404(User, id=teacher_id, role=User.Role.TEACHER)
            course = get_object_or_404(Course, id=course_id)
            batch = get_object_or_404(Batch, id=batch_id)
            
            assigned_subs = []
            if subject_ids:
                for sub_id in subject_ids:
                    sub = get_object_or_404(Subject, id=sub_id)
                    TeacherAssignment.objects.get_or_create(teacher=teacher, course=course, batch=batch, subject=sub)
                    assigned_subs.append(sub.name)
            elif subject_id:
                sub = get_object_or_404(Subject, id=subject_id)
                TeacherAssignment.objects.get_or_create(teacher=teacher, course=course, batch=batch, subject=sub)
                assigned_subs.append(sub.name)
            
            if assigned_subs:
                messages.success(request, f"Teacher assigned to {course.name} Batch {batch.name} for {', '.join(assigned_subs)}.")
            else:
                messages.warning(request, "No subjects were selected for assignment.")

        elif action in ['delete_class', 'delete_batch', 'delete_subject', 'delete_class_batch', 'delete_assignment']:
            item_id = request.POST.get('id')
            if action == 'delete_class':
                Course.objects.filter(id=item_id).delete()
            elif action == 'delete_batch':
                Batch.objects.filter(id=item_id).delete()
            elif action == 'delete_subject':
                Subject.objects.filter(id=item_id).delete()
            elif action == 'delete_assignment':
                TeacherAssignment.objects.filter(id=item_id).delete()
            messages.success(request, "Item deleted successfully.")

        if is_ajax(request):
            return JsonResponse({'success': True})
        return redirect('admin_academics')

    courses = Course.objects.all()
    batches = Batch.objects.all()
    subjects = Subject.objects.all()
    teacher_assignments = TeacherAssignment.objects.select_related('teacher', 'course', 'batch', 'subject').all()
    teachers = User.objects.filter(role=User.Role.TEACHER).prefetch_related('teacher_assignments__batch')

    context = {
        'classes': courses,
        'batches': batches,
        'subjects': subjects,
        'teacher_assignments': teacher_assignments,
        'teachers': teachers,
    }
    return render(request, 'admin/academics.html', context)


@admin_required
def admin_activities(request):
    if request.method == 'POST':
        action = request.POST.get('action')
        item_id = request.POST.get('id')

        if action == 'edit_live_class':
            lc = get_object_or_404(LiveClass, id=item_id)
            lc.title = request.POST.get('title', '').strip()
            lc.meeting_link = request.POST.get('meeting_link', '').strip()
            lc.description = request.POST.get('description', '').strip()
            scheduled_at = request.POST.get('scheduled_at')
            if scheduled_at:
                lc.scheduled_at = scheduled_at
            status = request.POST.get('status')
            if status in LiveClass.Status.values:
                lc.status = status
            lc.save()
            msg = "Live class updated successfully."

        elif action == 'edit_assignment_content':
            asgn = get_object_or_404(Assignment, id=item_id)
            asgn.title = request.POST.get('title', '').strip()
            asgn.question_text = request.POST.get('question_text', '').strip()
            asgn.total_marks = int(request.POST.get('total_marks', 100))
            due_date = request.POST.get('due_date')
            if due_date:
                asgn.due_date = due_date
            asgn.save()
            msg = "Assignment updated successfully."

        elif action == 'edit_exam':
            ex = get_object_or_404(Exam, id=item_id)
            ex.title = request.POST.get('title', '').strip()
            ex.total_marks = int(request.POST.get('total_marks', 100))
            scheduled_at = request.POST.get('scheduled_at')
            if scheduled_at:
                ex.scheduled_at = scheduled_at
            ex.save()
            msg = "Exam updated successfully."

        elif action == 'delete_live_class':
            LiveClass.objects.filter(id=item_id).delete()
            msg = "Live class deleted."
        elif action == 'delete_assignment_content':
            Assignment.objects.filter(id=item_id).delete()
            msg = "Assignment deleted."
        elif action == 'delete_exam':
            Exam.objects.filter(id=item_id).delete()
            msg = "Exam deleted."

        if is_ajax(request):
            return JsonResponse({'success': True, 'message': msg})
        messages.success(request, msg)
        return redirect('admin_activities')

    live_classes = LiveClass.objects.select_related('teacher', 'course', 'batch').order_by('-scheduled_at')
    assignments = Assignment.objects.select_related('teacher', 'course', 'batch', 'subject').order_by('-due_date')
    exams = Exam.objects.select_related('teacher', 'course', 'batch', 'subject').order_by('-scheduled_at')

    context = {
        'live_classes': live_classes,
        'assignments': assignments,
        'exams': exams,
    }
    return render(request, 'admin/activities.html', context)


@admin_required
def admin_recorded_classes(request):
    """Admin-only management for recorded course videos."""
    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'create_video':
            course_ids = request.POST.getlist('course_ids')
            course_id = request.POST.get('course_id')
            subject_id = request.POST.get('subject_id')
            title = request.POST.get('title', '').strip()
            description = request.POST.get('description', '').strip()
            youtube_url = request.POST.get('youtube_url', '').strip()

            subject = get_object_or_404(Subject, id=subject_id) if subject_id else None
            
            created_videos = []
            if course_ids:
                for c_id in course_ids:
                    course = get_object_or_404(Course, id=c_id)
                    v = RecordedVideo.objects.create(
                        course=course,
                        subject=subject,
                        title=title,
                        description=description,
                        youtube_url=youtube_url
                    )
                    created_videos.append(v)
            elif course_id:
                course = get_object_or_404(Course, id=course_id)
                v = RecordedVideo.objects.create(
                    course=course,
                    subject=subject,
                    title=title,
                    description=description,
                    youtube_url=youtube_url
                )
                created_videos.append(v)

            if created_videos:
                course_names = ", ".join([v.course.name for v in created_videos])
                msg = f"Recorded video '{title}' added to course(s) '{course_names}'."
            else:
                msg = "No courses were selected."
            
            if is_ajax(request):
                return JsonResponse({'success': True, 'message': msg})
            messages.success(request, msg)

        elif action == 'edit_video':
            video_id = request.POST.get('id')
            v = get_object_or_404(RecordedVideo, id=video_id)
            v.title = request.POST.get('title', '').strip()
            v.description = request.POST.get('description', '').strip()
            v.youtube_url = request.POST.get('youtube_url', '').strip()
            course_id = request.POST.get('course_id')
            if course_id:
                v.course = get_object_or_404(Course, id=course_id)
            subject_id = request.POST.get('subject_id')
            if subject_id:
                v.subject = get_object_or_404(Subject, id=subject_id)
            else:
                v.subject = None
            v.save()
            msg = f"Recorded video '{v.title}' updated."
            if is_ajax(request):
                return JsonResponse({'success': True, 'message': msg})
            messages.success(request, msg)

        elif action == 'delete_video':
            video_id = request.POST.get('id')
            RecordedVideo.objects.filter(id=video_id).delete()
            msg = "Recorded video deleted."
            if is_ajax(request):
                return JsonResponse({'success': True, 'message': msg})
            messages.success(request, msg)

        return redirect('admin_recorded_classes')

    courses = Course.objects.prefetch_related('recorded_videos__subject').all()
    subjects = Subject.objects.all()

    context = {
        'courses': courses,
        'subjects': subjects,
    }
    return render(request, 'admin/recorded_classes.html', context)


@admin_required
def admin_get_course_videos(request, course_id):
    course = get_object_or_404(Course, id=course_id)
    videos = RecordedVideo.objects.filter(course=course).select_related('subject').order_by('subject__name', '-created_at')
    
    videos_list = []
    for v in videos:
        videos_list.append({
            'id': v.id,
            'title': v.title,
            'description': v.description,
            'youtube_url': v.youtube_url,
            'subject_id': v.subject.id if v.subject else None,
            'subject_name': v.subject.name if v.subject else None,
            'created_at': v.created_at.strftime('%Y-%m-%d %H:%M')
        })
    return JsonResponse({'success': True, 'videos': videos_list})
