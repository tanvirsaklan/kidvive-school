from django.urls import path
from core import views

urlpatterns = [
    # Root redirect
    path('', views.login_view, name='home'),

    # Authentication & Registration
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('forgot-password/', views.forgot_password_view, name='forgot_password'),

    # Admin Dashboard & Custom Management
    path('admin/', views.admin_dashboard, name='admin_dashboard'),
    path('admin/users/', views.admin_users, name='admin_users'),
    path('admin/academics/', views.admin_academics, name='admin_academics'),
    path('admin/activities/', views.admin_activities, name='admin_activities'),
    path('admin/recorded-classes/', views.admin_recorded_classes, name='admin_recorded_classes'),

    # Teacher Dashboard & Management
    path('teacher/', views.teacher_dashboard, name='teacher_dashboard'),
    path('teacher/live-classes/', views.teacher_live_classes, name='teacher_live_classes'),
    path('teacher/attendance/', views.teacher_attendance_sheet, name='teacher_attendance_sheet'),
    path('teacher/assignments/', views.teacher_assignments, name='teacher_assignments'),
    path('teacher/exams/', views.teacher_exams, name='teacher_exams'),
    path('teacher/exam/<int:exam_id>/submissions/', views.teacher_exam_submissions, name='teacher_exam_submissions'),
    path('teacher/submission/<int:submission_id>/grade/', views.teacher_grade_exam_submission, name='teacher_grade_exam_submission'),

    # Student Dashboard & Features
    path('student/', views.student_dashboard, name='student_dashboard'),
    path('student/live-classes/', views.student_live_classes, name='student_live_classes'),
    path('student/recorded-classes/', views.student_recorded_classes, name='student_recorded_classes'),
    path('student/assignments/', views.student_assignments, name='student_assignments'),
    path('student/exams/', views.student_exams, name='student_exams'),
    path('student/exam/<int:exam_id>/take/', views.take_exam, name='take_exam'),
    path('student/assignment/<int:assignment_id>/submit/', views.submit_assignment_view, name='submit_assignment'),
    path('student/reviews/', views.student_reviews, name='student_reviews'),

    # YouTube Dynamic Visibility Integration
    path('admin/youtube/connect/', views.admin_youtube_connect, name='admin_youtube_connect'),
    path('admin/youtube/oauth2callback/', views.admin_youtube_oauth_callback, name='admin_youtube_oauth_callback'),
    path('recorded-classes/watch/<int:video_id>/start/', views.recorded_video_watch_start, name='recorded_video_watch_start'),
    path('recorded-classes/watch/<int:video_id>/heartbeat/', views.recorded_video_watch_heartbeat, name='recorded_video_watch_heartbeat'),
    path('recorded-classes/watch/<int:video_id>/close/', views.recorded_video_watch_close, name='recorded_video_watch_close'),
]

