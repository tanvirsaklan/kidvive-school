from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Avg, Count
from django.utils import timezone
import datetime

from core.models import (
    User, SchoolClass, Batch, ClassBatch, Subject, TeacherAssignment,
    StudentProfile, ParentProfile, LiveClass, Assignment, AssignmentSubmission,
    Exam, ExamSubmission, ExamAnswer, RecordedPlaylist, RecordedVideo, StudentRecordedPlaylist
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

    total_classes = SchoolClass.objects.count()
    total_batches = Batch.objects.count()
    total_assignments = Assignment.objects.filter(created_at__year=year, created_at__month=month).count()
    total_exams = Exam.objects.filter(created_at__year=year, created_at__month=month).count()
    total_teachers = User.objects.filter(role=User.Role.TEACHER).count()
    total_students = User.objects.filter(role=User.Role.STUDENT).count()
    pending_approvals = User.objects.filter(is_approved=False).count()

    class_batches = ClassBatch.objects.all()
    engagement_labels = []
    engagement_data = []

    for cb in class_batches:
        avg_score = ExamSubmission.objects.filter(exam__class_batch=cb, submitted_at__year=year, submitted_at__month=month).aggregate(Avg('percentage'))['percentage__avg'] or 0
        engagement_labels.append(str(cb))
        engagement_data.append(round(avg_score, 1))

    classes = SchoolClass.objects.all()
    class_stats_labels = [c.name for c in classes]
    class_stats_data = []
    for c in classes:
        avg_perc = ExamSubmission.objects.filter(exam__class_batch__school_class=c).aggregate(Avg('percentage'))['percentage__avg'] or 0
        class_stats_data.append(round(avg_perc, 1))

    batches = Batch.objects.all()
    batch_stats_labels = [b.name for b in batches]
    batch_stats_data = []
    for b in batches:
        avg_perc = ExamSubmission.objects.filter(exam__class_batch__batch=b).aggregate(Avg('percentage'))['percentage__avg'] or 0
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
            u = get_object_or_404(User, id=user_id)
            u.is_approved = True
            u.save()
            msg = f"User {u.get_full_name() or u.username} approved successfully."
            if is_ajax(request):
                return JsonResponse({'success': True, 'message': msg})
            messages.success(request, msg)

        elif action == 'create_teacher':
            name = request.POST.get('name', '').strip()
            email = request.POST.get('email', '').strip().lower()
            password = request.POST.get('password', '')
            phone = request.POST.get('phone', '').strip()

            if User.objects.filter(email__iexact=email).exists():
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
            phone = request.POST.get('phone', '').strip()
            if name:
                u.first_name = name.split(' ')[0]
                u.last_name = ' '.join(name.split(' ')[1:]) if ' ' in name else ''
            u.phone = phone
            u.save()
            msg = f"User {u.get_full_name() or u.username} updated."
            if is_ajax(request):
                return JsonResponse({'success': True, 'message': msg})
            messages.success(request, msg)

        elif action == 'assign_student_class':
            student_id = request.POST.get('student_id')
            class_batch_id = request.POST.get('class_batch_id')
            student = get_object_or_404(StudentProfile, id=student_id)
            if class_batch_id:
                cb = get_object_or_404(ClassBatch, id=class_batch_id)
                student.class_batch = cb
            else:
                student.class_batch = None
            student.save()
            msg = "Student class assignment updated."
            if is_ajax(request):
                return JsonResponse({'success': True, 'message': msg})
            messages.success(request, msg)

        elif action == 'link_parent_child':
            parent_id = request.POST.get('parent_id')
            student_id = request.POST.get('student_id')
            parent = get_object_or_404(ParentProfile, id=parent_id)
            student = get_object_or_404(StudentProfile, id=student_id)
            parent.children.add(student)
            msg = "Parent linked to student successfully."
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

    teachers = User.objects.filter(role=User.Role.TEACHER)
    students = StudentProfile.objects.select_related('user', 'class_batch').all()
    parents = ParentProfile.objects.select_related('user').prefetch_related('children').all()
    pending_users = User.objects.filter(is_approved=False)
    class_batches = ClassBatch.objects.all()

    context = {
        'teachers': teachers,
        'students': students,
        'parents': parents,
        'pending_users': pending_users,
        'class_batches': class_batches,
    }
    return render(request, 'admin/users.html', context)


@admin_required
def admin_academics(request):
    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'create_class':
            name = request.POST.get('name', '').strip()
            if name:
                SchoolClass.objects.get_or_create(name=name)
                messages.success(request, f"Class '{name}' created.")

        elif action == 'edit_class':
            class_id = request.POST.get('id')
            name = request.POST.get('name', '').strip()
            c = get_object_or_404(SchoolClass, id=class_id)
            if name:
                c.name = name
                c.save()
                messages.success(request, f"Class updated to '{name}'.")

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

        elif action == 'create_class_batch':
            class_id = request.POST.get('class_id')
            batch_id = request.POST.get('batch_id')
            c = get_object_or_404(SchoolClass, id=class_id)
            b = get_object_or_404(Batch, id=batch_id)
            ClassBatch.objects.get_or_create(school_class=c, batch=b)
            messages.success(request, f"Assigned {c.name} - Batch {b.name}.")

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
            class_batch_id = request.POST.get('class_batch_id')
            subject_id = request.POST.get('subject_id')
            teacher = get_object_or_404(User, id=teacher_id, role=User.Role.TEACHER)
            cb = get_object_or_404(ClassBatch, id=class_batch_id)
            sub = get_object_or_404(Subject, id=subject_id)
            TeacherAssignment.objects.get_or_create(teacher=teacher, class_batch=cb, subject=sub)
            messages.success(request, f"Teacher assigned to {cb} for {sub.name}.")

        elif action in ['delete_class', 'delete_batch', 'delete_subject', 'delete_class_batch', 'delete_assignment']:
            item_id = request.POST.get('id')
            if action == 'delete_class':
                SchoolClass.objects.filter(id=item_id).delete()
            elif action == 'delete_batch':
                Batch.objects.filter(id=item_id).delete()
            elif action == 'delete_subject':
                Subject.objects.filter(id=item_id).delete()
            elif action == 'delete_class_batch':
                ClassBatch.objects.filter(id=item_id).delete()
            elif action == 'delete_assignment':
                TeacherAssignment.objects.filter(id=item_id).delete()
            messages.success(request, "Item deleted successfully.")

        if is_ajax(request):
            return JsonResponse({'success': True})
        return redirect('admin_academics')

    classes = SchoolClass.objects.all()
    batches = Batch.objects.all()
    class_batches = ClassBatch.objects.select_related('school_class', 'batch').all()
    subjects = Subject.objects.all()
    teacher_assignments = TeacherAssignment.objects.select_related('teacher', 'class_batch', 'subject').all()
    teachers = User.objects.filter(role=User.Role.TEACHER)

    context = {
        'classes': classes,
        'batches': batches,
        'class_batches': class_batches,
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

    live_classes = LiveClass.objects.select_related('teacher', 'class_batch').order_by('-scheduled_at')
    assignments = Assignment.objects.select_related('teacher', 'class_batch', 'subject').order_by('-created_at')
    exams = Exam.objects.select_related('teacher', 'class_batch', 'subject').order_by('-created_at')

    context = {
        'live_classes': live_classes,
        'assignments': assignments,
        'exams': exams,
    }
    return render(request, 'admin/activities.html', context)


@admin_required
def admin_recorded_classes(request):
    """Admin-only management for recorded playlists, video uploads, and student playlist assignments."""
    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'create_playlist':
            title = request.POST.get('title', '').strip()
            description = request.POST.get('description', '').strip()
            if title:
                RecordedPlaylist.objects.create(title=title, description=description)
                msg = f"Recorded Playlist '{title}' created."
                if is_ajax(request):
                    return JsonResponse({'success': True, 'message': msg})
                messages.success(request, msg)

        elif action == 'edit_playlist':
            playlist_id = request.POST.get('id')
            pl = get_object_or_404(RecordedPlaylist, id=playlist_id)
            pl.title = request.POST.get('title', '').strip()
            pl.description = request.POST.get('description', '').strip()
            pl.save()
            msg = f"Playlist '{pl.title}' updated."
            if is_ajax(request):
                return JsonResponse({'success': True, 'message': msg})
            messages.success(request, msg)

        elif action == 'delete_playlist':
            playlist_id = request.POST.get('id')
            RecordedPlaylist.objects.filter(id=playlist_id).delete()
            msg = "Playlist deleted."
            if is_ajax(request):
                return JsonResponse({'success': True, 'message': msg})
            messages.success(request, msg)

        elif action == 'create_video':
            playlist_id = request.POST.get('playlist_id')
            title = request.POST.get('title', '').strip()
            description = request.POST.get('description', '').strip()
            youtube_url = request.POST.get('youtube_url', '').strip()
            video_file = request.FILES.get('video_file')

            pl = get_object_or_404(RecordedPlaylist, id=playlist_id)
            RecordedVideo.objects.create(
                playlist=pl,
                title=title,
                description=description,
                youtube_url=youtube_url,
                video_file=video_file
            )
            msg = f"Recorded video '{title}' added to playlist '{pl.title}'."
            if is_ajax(request):
                return JsonResponse({'success': True, 'message': msg})
            messages.success(request, msg)

        elif action == 'edit_video':
            video_id = request.POST.get('id')
            v = get_object_or_404(RecordedVideo, id=video_id)
            v.title = request.POST.get('title', '').strip()
            v.description = request.POST.get('description', '').strip()
            v.youtube_url = request.POST.get('youtube_url', '').strip()
            file_up = request.FILES.get('video_file')
            if file_up:
                v.video_file = file_up
            playlist_id = request.POST.get('playlist_id')
            if playlist_id:
                v.playlist = get_object_or_404(RecordedPlaylist, id=playlist_id)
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

        elif action == 'assign_playlist_student':
            student_id = request.POST.get('student_id')
            playlist_id = request.POST.get('playlist_id')
            student = get_object_or_404(StudentProfile, id=student_id)
            playlist = get_object_or_404(RecordedPlaylist, id=playlist_id)
            StudentRecordedPlaylist.objects.get_or_create(student=student, playlist=playlist)
            msg = f"Playlist '{playlist.title}' assigned to {student.user.get_full_name() or student.user.username}."
            if is_ajax(request):
                return JsonResponse({'success': True, 'message': msg})
            messages.success(request, msg)

        elif action == 'unassign_playlist_student':
            student_id = request.POST.get('student_id')
            playlist_id = request.POST.get('playlist_id')
            StudentRecordedPlaylist.objects.filter(student_id=student_id, playlist_id=playlist_id).delete()
            msg = "Student playlist assignment removed."
            if is_ajax(request):
                return JsonResponse({'success': True, 'message': msg})
            messages.success(request, msg)

        return redirect('admin_recorded_classes')

    playlists = RecordedPlaylist.objects.prefetch_related('videos', 'assigned_students__student__user').all()
    students = StudentProfile.objects.select_related('user', 'class_batch').all()

    context = {
        'playlists': playlists,
        'students': students,
    }
    return render(request, 'admin/recorded_classes.html', context)
