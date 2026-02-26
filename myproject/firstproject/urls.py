from django.urls import path
from . import views
from .views import password_reset_start, password_reset_change

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('users/', views.users_list, name='users_list'),
    path('users/create/', views.user_create, name='user_create'),
    path('users/<int:pk>/approve/', views.user_approve, name='user_approve'),
    path('users/<int:pk>/reject/', views.user_reject, name='user_reject'),
    path('users/<int:pk>/edit/', views.user_edit, name='user_edit'),
    path('users/<int:pk>/delete/', views.user_delete, name='user_delete'),
    path('users/<int:pk>/block/', views.user_block, name='user_block'),
    path('users/<int:pk>/unblock/', views.user_unblock, name='user_unblock'),
    path('users/backup/', views.user_backup, name='user_backup'),

    path('api/users/', views.api_users_list, name='api_users_list'),
    path('api/users/<int:pk>/edit/', views.api_user_edit, name='api_user_edit'),
    path('api/users/<int:pk>/delete/', views.api_user_delete, name='api_user_delete'),

    path('disciplines/', views.disciplines_list, name='disciplines_list'),
    path('disciplines/create/', views.discipline_create, name='discipline_create'),
    path('disciplines/<int:pk>/edit/', views.discipline_edit, name='discipline_edit'),
    path('disciplines/<int:pk>/delete/', views.discipline_delete, name='discipline_delete'),
    path('disciplines/<int:pk>/toggle/', views.discipline_toggle, name='discipline_toggle'),
    path('disciplines/backup/', views.discipline_backup, name='discipline_backup'),

    path('api/disciplines/', views.api_disciplines_list, name='api_disciplines_list'),
    path('api/disciplines/<int:pk>/edit/', views.api_discipline_edit, name='api_discipline_edit'),
    path('api/disciplines/<int:pk>/delete/', views.api_discipline_delete, name='api_discipline_delete'),

    path('groups/', views.groups_list, name='groups_list'),
    path('groups/create/', views.group_create, name='group_create'),
    path('groups/<int:pk>/edit/', views.group_edit, name='group_edit'),
    path('groups/<int:pk>/delete/', views.group_delete, name='group_delete'),
    path('groups/<int:pk>/toggle/', views.group_toggle, name='group_toggle'),
    path('groups/backup/', views.group_backup, name='group_backup'),

    path('api/groups/', views.api_groups_list, name='api_groups_list'),
    path('api/groups/<int:pk>/edit/', views.api_group_edit, name='api_group_edit'),
    path('api/groups/<int:pk>/delete/', views.api_group_delete, name='api_group_delete'),

    path('buildings-audiences/', views.buildings_audiences, name='buildings_audiences'),
    path('buildings/', views.buildings_list, name='buildings_list'),
    path('buildings/create/', views.buildings_create, name='buildings_create'),
    path('buildings/<int:pk>/edit/', views.buildings_edit, name='buildings_edit'),
    path('buildings/<int:pk>/delete/', views.buildings_delete, name='buildings_delete'),
    path('buildings/<int:pk>/toggle/', views.buildings_toggle, name='buildings_toggle'),
    path('buildings/backup/', views.building_backup, name='building_backup'),

    path('api/buildings/', views.api_buildings_list, name='api_buildings_list'),
    path('api/buildings/<int:pk>/edit/', views.api_building_edit, name='api_building_edit'),
    path('api/buildings/<int:pk>/delete/', views.api_building_delete, name='api_building_delete'),

    path('classrooms/', views.classrooms_list, name='classrooms_list'),
    path('classrooms/create/', views.classrooms_create, name='classrooms_create'),
    path('classrooms/<int:pk>/edit/', views.classrooms_edit, name='classrooms_edit'),
    path('classrooms/<int:pk>/delete/', views.classrooms_delete, name='classrooms_delete'),
    path('classrooms/<int:pk>/toggle/', views.classrooms_toggle, name='classrooms_toggle'),
    path('classrooms/backup/', views.classroom_backup, name='classroom_backup'),

    path('api/classrooms/', views.api_classrooms_list, name='api_classrooms_list'),
    path('api/classrooms/<int:pk>/edit/', views.api_classroom_edit, name='api_classroom_edit'),
    path('api/classrooms/<int:pk>/delete/', views.api_classroom_delete, name='api_classroom_delete'),

    path('teachers/', views.teachers_list, name='teachers_list'),
    path('teachers/assignment/create/', views.teacher_assignment_create, name='teacher_assignment_create'),
    path('teachers/assignment/<int:pk>/delete/', views.teacher_assignment_delete, name='teacher_assignment_delete'),
    path('teachers/backup/', views.teacher_backup, name='teacher_backup'),

    path('api/teachers/', views.api_teachers_list, name='api_teachers_list'),
    path('api/teachers/<int:pk>/edit/', views.api_teacher_edit, name='api_teacher_edit'),
    path('api/teachers/<int:pk>/delete/', views.api_teacher_delete, name='api_teacher_delete'),
    path('recent-activity/', views.recent_activity, name='recent_activity'),

    path("form_schedule/", views.form_schedule, name="form_schedule"),
    path("teacher_schedule/<int:teacher_id>/", views.teacher_schedule, name="teacher_schedule"),
    path('schedule/delete/', views.delete_schedule, name='delete_schedule'),

    path('requests/', views.requests_list, name='requests_list'),
    path('requests/create/', views.request_create, name='request_create'),
    path('requests/<int:pk>/edit/', views.request_edit, name='request_edit'),
    path('requests/<int:pk>/delete/', views.request_delete, name='request_delete'),
    path('requests/<int:pk>/approve/', views.request_approve, name='request_approve'),
    path('requests/<int:pk>/reject/', views.request_reject, name='request_reject'),

    path('password-reset/', password_reset_start, name='password_reset_start'),
    path('password-reset/change/', password_reset_change, name='password_reset_change'),
    path('analytics/', views.analytics, name='analytics'),
    path('analytics/export-pdf/', views.analytics_export_pdf, name='analytics_export_pdf'),
]
