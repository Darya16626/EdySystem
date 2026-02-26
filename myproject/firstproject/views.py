from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.db.models import Q, Count, Sum, F
from django.views.decorators.csrf import csrf_exempt
from django.db import connection
from django.template.loader import render_to_string
import json
import random
from collections import defaultdict
from io import StringIO
from datetime import timedelta

# ✅ ВСЕ импорты моделей
from .models import (
    User,
    Discipline,
    StudyGroup,
    Building,
    Classroom,
    TeacherAssignment,
    UserAction,
    UserSchedule,
    Request
)

# Импорты форм
from .forms import (
    RegisterForm,
    LoginForm,
    DisciplineForm,
    StudyGroupForm,
    BuildingForm,
    ClassroomForm,
    TeacherAssignmentForm,
    RequestForm,
)

@login_required
def analytics(request):
    """Аналитика системы - ✅ ПОЛНОСТЬЮ РАБОЧИЙ КОД"""
    
    # ✅ Базовая статистика
    total_users = User.objects.filter(is_active=True).count()
    total_disciplines = Discipline.objects.filter(is_active=True).count()
    total_groups = StudyGroup.objects.filter(is_active=True).count()
    total_buildings = Building.objects.filter(is_active=True).count()
    total_classrooms = Classroom.objects.filter(is_active=True).count()
    
    # ✅ Нагрузка преподавателей - УПРОЩЕННО БЕЗ F()
    teacher_loads = list(User.objects.filter(
        is_active=True,
        teacher_assignments__isnull=False
    ).annotate(
        total_hours=Sum('teacher_assignments__hours_per_week')
    ).values(
        'first_name', 
        'last_name', 
        'total_hours'
    ).order_by('-total_hours')[:10])
    
    # ✅ Недавние действия (последние 30 дней) - УПРОЩЕННО
    recent_actions = list(UserAction.objects.filter(
        timestamp__gte=timezone.now() - timedelta(days=30)
    ).extra(
        select={'date': 'DATE(timestamp)'}
    ).values('date').annotate(
        count=Count('id')
    ).order_by('date'))
    
    # ✅ Популярные аудитории - УПРОЩЕННО
    classroom_usage = list(UserSchedule.objects.filter(
        is_active=True
    ).values(
        'classroom__number',
        'classroom__building__name'
    ).annotate(
        count=Count('id')
    ).order_by('-count')[:10])
    
    # ✅ Подготовка данных для графиков
    teacher_chart_labels = [f"{t['first_name'] or ''} {t['last_name'] or ''}".strip() for t in teacher_loads]
    teacher_chart_data = [t['total_hours'] or 0 for t in teacher_loads]
    
    actions_chart_labels = [str(action['date']) for action in recent_actions]
    actions_chart_data = [action['count'] for action in recent_actions]
    
    context = {
        'total_users': total_users,
        'total_disciplines': total_disciplines,
        'total_groups': total_groups,
        'total_buildings': total_buildings,
        'total_classrooms': total_classrooms,
        'teacher_loads': teacher_loads,
        'recent_actions': recent_actions,
        'classroom_usage': classroom_usage,
        
        # ✅ Данные для графиков (JSON-готовые)
        'teacher_chart_labels': json.dumps(teacher_chart_labels),
        'teacher_chart_data': json.dumps(teacher_chart_data),
        'actions_chart_labels': json.dumps(actions_chart_labels),
        'actions_chart_data': json.dumps(actions_chart_data),
        
        'analytics_stats': {'total_charts': 5}
    }
    return render(request, 'analytics.html', context)

@login_required
def analytics_export_pdf(request):
    """Экспорт аналитики в HTML отчет"""
    
    # ✅ Получаем данные через Django ORM
    total_users = User.objects.filter(is_active=True).count()
    total_disciplines = Discipline.objects.filter(is_active=True).count()
    total_groups = StudyGroup.objects.filter(is_active=True).count()
    total_buildings = Building.objects.filter(is_active=True).count()
    total_classrooms = Classroom.objects.filter(is_active=True).count()

    # ✅ Создаем HTML отчет
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>🚀 Аналитический отчет системы</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 40px; }}
            .header {{ text-align: center; color: #1e40af; margin-bottom: 40px; }}
            table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
            th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
            th {{ background-color: #1e40af; color: white; }}
            .stats {{ font-size: 24px; font-weight: bold; }}
            .footer {{ margin-top: 40px; text-align: center; font-size: 12px; color: #666; }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>🚀 Аналитический отчет системы</h1>
            <p>Дата создания: {timezone.now().strftime('%d.%m.%Y %H:%M')}</p>
        </div>
        
        <table>
            <tr><th>📊 Показатель</th><th>🔢 Количество</th></tr>
            <tr><td>👥 Пользователи</td><td class="stats">{total_users}</td></tr>
            <tr><td>📚 Дисциплины</td><td class="stats">{total_disciplines}</td></tr>
            <tr><td>👥 Группы</td><td class="stats">{total_groups}</td></tr>
            <tr><td>🏢 Корпуса</td><td class="stats">{total_buildings}</td></tr>
            <tr><td>📖 Аудитории</td><td class="stats">{total_classrooms}</td></tr>
        </table>
        
        <div class="footer">
            <p>Отчет сгенерирован автоматически системой UtopiaGrid</p>
        </div>
    </body>
    </html>
    """
    
    # ✅ Возвращаем HTML файл для скачивания
    response = HttpResponse(html_content, content_type='text/html; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="analytics_report.html"'
    return response



@login_required
def requests_list(request):
    # Все заявки пользователя (отправитель или получатель)
    requests = Request.objects.filter(
        Q(sender=request.user) | Q(recipient=request.user)
    ).select_related('sender', 'recipient').order_by('-created_at')

    return render(request, 'requests_list.html', {
        'requests': requests
    })


@login_required
def request_create(request):
    if request.method == 'POST':
        form = RequestForm(request.POST, user=request.user)
        if form.is_valid():
            req = form.save(commit=False)
            req.sender = request.user
            req.save()
            messages.success(request, 'Заявка успешно отправлена.')
            return redirect('requests_list')
    else:
        form = RequestForm(user=request.user)

    return render(request, 'request_form.html', {
        'form': form,
        'title': 'Новая заявка'
    })


@login_required
def request_edit(request, pk):
    req = get_object_or_404(Request, pk=pk)

    if req.sender != request.user:
        messages.error(request, 'Вы не можете редактировать эту заявку.')
        return redirect('requests_list')

    if request.method == 'POST':
        form = RequestForm(request.POST, instance=req, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Заявка обновлена.')
            return redirect('requests_list')
    else:
        form = RequestForm(instance=req, user=request.user)

    return render(request, 'request_form.html', {
        'form': form,
        'title': 'Редактировать заявку'
    })


@login_required
def request_delete(request, pk):
    req = get_object_or_404(Request, pk=pk)

    if req.sender != request.user:
        messages.error(request, 'Вы не можете удалить эту заявку.')
        return redirect('requests_list')

    if request.method == 'POST':
        req.delete()
        messages.success(request, 'Заявка удалена.')
        return redirect('requests_list')

    return render(request, 'request_confirm_delete.html', {
        'request_obj': req
    })


@login_required
def request_approve(request, pk):
    req = get_object_or_404(Request, pk=pk)

    if req.recipient != request.user:
        messages.error(request, 'Вы не можете одобрить эту заявку.')
        return redirect('requests_list')

    req.status = 'approved'
    req.save()
    messages.success(request, 'Заявка одобрена.')
    return redirect('requests_list')


@login_required
def request_reject(request, pk):
    req = get_object_or_404(Request, pk=pk)

    if req.recipient != request.user:
        messages.error(request, 'Вы не можете отклонить эту заявку.')
        return redirect('requests_list')

    req.status = 'rejected'
    req.save()
    messages.success(request, 'Заявка отклонена.')
    return redirect('requests_list')





# Константы расписания
DAYS = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
SLOTS = [
    ("08:00", "09:30"),
    ("09:45", "11:15"),
    ("11:30", "13:00"),
    ("13:30", "15:00"),
    ("15:15", "16:45"),
]


def _run_schedule_algorithm():
    """Алгоритм формирования расписания на неделю."""
    assignments = TeacherAssignment.objects.filter(
        is_active=True,
        group__is_active=True,
        discipline__is_active=True,
    ).select_related("discipline", "group", "teacher").distinct()

    schedule = []

    for ass in assignments:
        num_lessons = getattr(ass, 'hours_per_week', 2)

        for _ in range(num_lessons):
            day = random.choice(DAYS)
            slot = random.choice(SLOTS)
            classroom = Classroom.objects.filter(is_active=True).order_by('?').first()

            first = getattr(ass.teacher, 'first_name', '').strip()
            last = getattr(ass.teacher, 'last_name', '').strip()
            if first or last:
                teacher_full_name = f"{first} {last}".strip()
            else:
                teacher_full_name = ass.teacher.email

            schedule.append({
                "discipline": ass.discipline,
                "group": ass.group,
                "teacher": ass.teacher,
                "teacher_name": teacher_full_name,
                "day": day,
                "start_time": slot[0],
                "end_time": slot[1],
                "classroom": classroom,
                "building": classroom.building if classroom else None,
            })

    return schedule


@login_required
def form_schedule(request):
    """Основная страница формирования расписания с полным CRUD"""
    if request.method == "POST":
        action = request.POST.get('action')

        if action == 'regenerate':
            UserSchedule.objects.all().delete()
            raw_schedule = _run_schedule_algorithm()
            created_count = 0
            for item in raw_schedule:
                try:
                    UserSchedule.objects.create(
                        user=item["teacher"],
                        day=item["day"],
                        start_time=item["start_time"],
                        end_time=item["end_time"],
                        discipline=item["discipline"],
                        group=item["group"],
                        classroom=item["classroom"],
                        building=item["building"],
                        teacher_name=item["teacher_name"]
                    )
                    created_count += 1
                except Exception:
                    continue

            messages.success(request, f"✅ Расписание переформировано! Создано {created_count} занятий.")
            return redirect('form_schedule')

        elif action == 'save':
            try:
                schedule_id = request.POST.get('schedule_id')
                day = request.POST.get('day')
                start_time = request.POST.get('start_time')

                discipline_id = request.POST.get('discipline')
                group_id = request.POST.get('group')
                classroom_id = request.POST.get('classroom') or None

                teacher_id = request.POST.get('teacher_id')
                teacher = get_object_or_404(User, id=teacher_id, role="teacher")

                assignments = TeacherAssignment.objects.filter(
                    teacher=teacher,
                    is_active=True,
                    group__is_active=True,
                    discipline__is_active=True,
                )

                discipline_qs = Discipline.objects.filter(
                    id__in=assignments.values_list('discipline_id', flat=True)
                ).filter(is_active=True)

                group_qs = StudyGroup.objects.filter(
                    id__in=assignments.values_list('group_id', flat=True)
                ).filter(is_active=True)

                discipline = get_object_or_404(discipline_qs, id=discipline_id)
                group = get_object_or_404(group_qs, id=group_id)

                classroom = get_object_or_404(Classroom, id=classroom_id, is_active=True) if classroom_id else None

                slot_index = next((i for i, slot in enumerate(SLOTS) if slot[0] == start_time), 0)
                end_time = SLOTS[slot_index][1]

                first = getattr(teacher, 'first_name', '').strip()
                last = getattr(teacher, 'last_name', '').strip()
                if first or last:
                    teacher_full_name = f"{first} {last}".strip()
                else:
                    teacher_full_name = teacher.email

                if schedule_id:
                    schedule = get_object_or_404(UserSchedule, id=schedule_id)
                    schedule.day = day
                    schedule.start_time = start_time
                    schedule.end_time = end_time
                    schedule.discipline = discipline
                    schedule.group = group
                    schedule.classroom = classroom
                    schedule.building = classroom.building if classroom else None
                    schedule.user = teacher
                    schedule.teacher_name = teacher_full_name
                    schedule.save()
                    return JsonResponse({'success': True, 'message': 'Занятие обновлено'})
                else:
                    UserSchedule.objects.create(
                        user=teacher,
                        day=day,
                        start_time=start_time,
                        end_time=end_time,
                        discipline=discipline,
                        group=group,
                        classroom=classroom,
                        building=classroom.building if classroom else None,
                        teacher_name=teacher_full_name
                    )
                    return JsonResponse({'success': True, 'message': 'Занятие добавлено'})
            except Exception as e:
                return JsonResponse({'success': False, 'error': str(e)})

    schedules = UserSchedule.objects.select_related(
        'discipline', 'group', 'classroom', 'building', 'user'
    ).filter(is_active=True).order_by('user', 'day', 'start_time')

    teacher_schedules = defaultdict(list)
    for item in schedules:
        teacher_schedules[item.user].append(item)

    # Подсчет уроков по дням для каждого преподавателя
    teacher_day_counts = {}
    for teacher, schedule_list in teacher_schedules.items():
        day_counts = {day: 0 for day in DAYS}
        for item in schedule_list:
            day_counts[item.day] += 1
        teacher_day_counts[teacher.id] = day_counts

    teacher_assignments = {}
    for teacher in teacher_schedules.keys():
        ass_list = TeacherAssignment.objects.filter(
            teacher=teacher,
            is_active=True,
        ).select_related('discipline', 'group')
        teacher_assignments[teacher.id] = {
            'disciplines': [
                {'id': a.discipline.id, 'name': a.discipline.name}
                for a in ass_list
            ],
            'groups': [
                {'id': a.group.id, 'name': a.group.name}
                for a in ass_list
            ],
        }

    context = {
        'schedule_data': dict(teacher_schedules),
        'teacher_day_counts': teacher_day_counts,
        'DAYS': DAYS,
        'SLOTS': SLOTS,
        'disciplines': Discipline.objects.filter(is_active=True).order_by('name'),
        'groups': StudyGroup.objects.filter(is_active=True).order_by('name'),
        'classrooms': Classroom.objects.filter(is_active=True).select_related('building').order_by('building__name', 'number'),
        'teacher_assignments': teacher_assignments,
    }
    return render(request, "form_schedule.html", context)


@csrf_exempt
@login_required
def delete_schedule(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body.decode('utf-8'))
            schedule_id = data.get('schedule_id')

            deleted_count, _ = UserSchedule.objects.filter(
                id=schedule_id,
                user=request.user
            ).delete()

            if deleted_count > 0:
                return JsonResponse({'success': True, 'message': 'Занятие удалено'})
            else:
                return JsonResponse({'success': False, 'error': 'Занятие не найдено'})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    return JsonResponse({'error': 'Invalid request'}, status=400)


@login_required
def teacher_schedule(request, teacher_id):
    teacher = get_object_or_404(User, id=teacher_id)

    if teacher.role != "teacher":
        messages.warning(request, "Просмотр расписания доступен только преподавателям.")
        return redirect("dashboard")

    schedule = UserSchedule.objects.filter(
        user=teacher,
        is_active=True
    ).select_related('discipline', 'group', 'classroom', 'building').order_by('day', 'start_time')

    context = {
        "teacher": teacher,
        "schedule": schedule,
        "days": DAYS,
        "slots": SLOTS,
    }
    return render(request, "teacher_schedule.html", context)


def is_employee(user):
    return getattr(user, 'role', '') == "employee"


from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.db.models import Count, Q, Sum
from .models import (
    StudyGroup, User, Discipline, Building, Classroom, 
    TeacherAssignment, UserAction, UserSchedule, Request
)

@login_required
def dashboard(request):
    user = request.user

    if user.role == "admin":
        # ✅ СТАТИСТИКА ИЗ БАЗЫ ДАННЫХ
        groups_count = StudyGroup.objects.filter(is_active=True).count()
        total_teachers = User.objects.filter(role='teacher', status='active', is_active=True).count()
        disciplines_count = Discipline.objects.filter(is_active=True).count()
        buildings_count = Building.objects.filter(is_active=True).count()
        classrooms_count = Classroom.objects.filter(is_active=True).count()
        
        # Статистика пользователей
        active_users = User.objects.filter(status='active', is_active=True).count()
        
        # Недавние действия
        recent_actions_count = UserAction.objects.count()
        
        # Статус расписания (проверим опубликованные записи)
        published_schedules = UserSchedule.objects.filter(is_active=True).count() > 0
        
        # Дополнительная статистика для Quick Stats
        total_students = StudyGroup.objects.filter(is_active=True).aggregate(
            total=Sum('students_count')
        )['total'] or 0
        
        disciplines_active = Discipline.get_active_disciplines().count()
        
        # Средняя нагрузка преподавателей
        avg_teacher_hours = TeacherAssignment.objects.filter(
            is_active=True
        ).aggregate(avg_hours=Sum('hours_per_week'))['avg_hours'] or 0
        
        context = {
            "user": user,
            "groups_count": groups_count,
            "total_teachers": total_teachers,
            "disciplines_count": disciplines_count,
            "buildings_count": buildings_count,
            "classrooms_count": classrooms_count,
            "active_users": active_users,
            "recent_actions_count": recent_actions_count,
            "published_schedules": "Опубликовано" if published_schedules else "Черновик",
            "total_students": total_students,
            "disciplines_active": disciplines_active,
            "avg_teacher_hours": round(avg_teacher_hours / total_teachers, 1) if total_teachers > 0 else 0,
            "schedule_status": "published" if published_schedules else "draft"
        }
        
        return render(request, "admin_dashboard.html", context)
    
    elif user.role == "employee":
        return render(request, "employee_dashboard.html", {"user": user})
    
    elif user.role == "teacher":
        schedules = UserSchedule.objects.filter(user=user, is_active=True)
        schedule_by_day = {}
        for day, _ in UserSchedule.DAYS_CHOICES:
            schedule_by_day[day] = []

        for item in schedules:
            schedule_by_day[item.day].append(item)

        user_schedules_count = schedules.count()
        total_students = StudyGroup.objects.filter(is_active=True).aggregate(
            total=Sum('students_count')
        )['total'] or 0

        return render(
            request,
            "teacher_dashboard.html",
            {
                "user": user,
                "user_schedules_count": user_schedules_count,
                "total_students": total_students,
                "schedule_by_day": schedule_by_day,
                "SLOTS": UserSchedule.SLOTS,
            }
        )

    return redirect("logout")

from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import render, redirect
from django.http import HttpResponseRedirect
from .models import UserAction

@login_required
def recent_activity(request):
    # последние 50 действий текущего пользователя
    actions = UserAction.objects.filter(
        user=request.user
    ).select_related('user').order_by('-timestamp')[:50]  # добавлен order_by для актуальности
    
    if request.method == 'POST' and 'clear_history' in request.POST:
        # Очищаем историю действий пользователя
        deleted_count, _ = UserAction.objects.filter(user=request.user).delete()
        messages.success(request, f'История очищена. Удалено {deleted_count} записей.')
        return HttpResponseRedirect(request.path)  # перенаправляем на ту же страницу
    
    return render(request, 'recent_activity.html', {
        'actions': actions,
    })



@login_required
def user_backup(request):
    if request.method == "POST":
        users = User.objects.all()
        data = [
            {
                "id": u.pk,
                "email": u.email,
                "last_name": u.last_name,
                "first_name": u.first_name,
                "patronymic": u.patronymic,
                "role": u.role,
                "phone": u.phone,
                "status": u.status,
                "is_confirmed": u.is_confirmed,
                "is_active": u.is_active,
                "registration_date": u.registration_date.isoformat(),
                "last_login": u.last_login.isoformat() if u.last_login else None,
                "full_name": u.full_name,
            }
            for u in users
        ]
        json_data = json.dumps(data, ensure_ascii=False, indent=2)

        response = HttpResponse(json_data, content_type="application/json")
        response["Content-Disposition"] = 'attachment; filename="users_backup.json"'
        return response

    # GET — показываем страницу
    users = User.objects.all()
    data = [
        {
            "id": u.pk,
            "email": u.email,
            "last_name": u.last_name,
            "first_name": u.first_name,
            "patronymic": u.patronymic,
            "role": u.role,
            "phone": u.phone,
            "status": u.status,
            "is_confirmed": u.is_confirmed,
            "is_active": u.is_active,
            "registration_date": u.registration_date.isoformat(),
            "last_login": u.last_login.isoformat() if u.last_login else None,
            "full_name": u.full_name,
        }
        for u in users
    ]
    backup_data = json.dumps(data, ensure_ascii=False, indent=2)

    return render(
        request,
        "user_backup.html",
        {"backup_data": backup_data},
    )



@login_required
def teacher_backup(request):
    if request.method == "POST":
        teachers = User.objects.filter(
            role="teacher",
            is_active=True,
        ).select_related("teacher_assignments")
        data = [
            {
                "id": t.pk,
                "email": t.email,
                "last_name": t.last_name,
                "first_name": t.first_name,
                "patronymic": t.patronymic,
                "phone": t.phone,
                "status": t.status,
                "role": t.role,
                "registration_date": t.registration_date.isoformat(),
                "last_login": t.last_login.isoformat() if t.last_login else None,
                "is_confirmed": t.is_confirmed,
                "is_active": t.is_active,
                "full_name": t.full_name,
            }
            for t in teachers
        ]
        json_data = json.dumps(data, ensure_ascii=False, indent=2)

        response = HttpResponse(json_data, content_type="application/json")
        response["Content-Disposition"] = 'attachment; filename="teachers_backup.json"'
        return response

    # GET — показываем страницу
    teachers = User.objects.filter(
        role="teacher",
        is_active=True,
    )
    data = [
        {
            "id": t.pk,
            "email": t.email,
            "last_name": t.last_name,
            "first_name": t.first_name,
            "patronymic": t.patronymic,
            "phone": t.phone,
            "status": t.status,
            "role": t.role,
            "registration_date": t.registration_date.isoformat(),
            "last_login": t.last_login.isoformat() if t.last_login else None,
            "is_confirmed": t.is_confirmed,
            "is_active": t.is_active,
            "full_name": t.full_name,
        }
        for t in teachers
    ]
    backup_data = json.dumps(data, ensure_ascii=False, indent=2)

    return render(
        request,
        "teacher_backup.html",
        {"backup_data": backup_data},
    )


@login_required
def classroom_backup(request):
    if request.method == "POST":
        classrooms = Classroom.objects.select_related("building").all()
        data = [
            {
                "id": c.pk,
                "number": c.number,
                "building_id": c.building.pk,
                "building_name": c.building.name,
                "building_short_name": c.building.short_name,
                "floor": c.floor,
                "capacity": c.capacity,
                "capacity_type": c.capacity_type,
                "equipment": c.equipment,
                "is_active": c.is_active,
                "created_at": c.created_at.isoformat(),
                "updated_at": c.updated_at.isoformat(),
            }
            for c in classrooms
        ]
        json_data = json.dumps(data, ensure_ascii=False, indent=2)

        response = HttpResponse(json_data, content_type="application/json")
        response["Content-Disposition"] = 'attachment; filename="classrooms_backup.json"'
        return response

    # GET — показываем страницу
    classrooms = Classroom.objects.select_related("building").all()
    data = [
        {
            "id": c.pk,
            "number": c.number,
            "building_id": c.building.pk,
            "building_name": c.building.name,
            "building_short_name": c.building.short_name,
            "floor": c.floor,
            "capacity": c.capacity,
            "capacity_type": c.capacity_type,
            "equipment": c.equipment,
            "is_active": c.is_active,
            "created_at": c.created_at.isoformat(),
            "updated_at": c.updated_at.isoformat(),
        }
        for c in classrooms
    ]
    backup_data = json.dumps(data, ensure_ascii=False, indent=2)

    return render(
        request,
        "classroom_backup.html",
        {"backup_data": backup_data},
    )


@login_required
def building_backup(request):
    if request.method == "POST":
        buildings = Building.objects.annotate(
            classrooms_count=Count("classrooms")
        ).all()
        data = [
            {
                "id": b.pk,
                "name": b.name,
                "short_name": b.short_name,
                "address": b.address,
                "floors_count": b.floors_count,
                "description": b.description,
                "is_active": b.is_active,
                "classrooms_count": b.classrooms_count,
                "created_at": b.created_at.isoformat(),
                "updated_at": b.updated_at.isoformat(),
            }
            for b in buildings
        ]
        json_data = json.dumps(data, ensure_ascii=False, indent=2)

        response = HttpResponse(json_data, content_type="application/json")
        response["Content-Disposition"] = 'attachment; filename="buildings_backup.json"'
        return response

    # GET — показываем страницу
    buildings = Building.objects.annotate(
        classrooms_count=Count("classrooms")
    ).all()
    data = [
        {
            "id": b.pk,
            "name": b.name,
            "short_name": b.short_name,
            "address": b.address,
            "floors_count": b.floors_count,
            "description": b.description,
            "is_active": b.is_active,
            "classrooms_count": b.classrooms_count,
            "created_at": b.created_at.isoformat(),
            "updated_at": b.updated_at.isoformat(),
        }
        for b in buildings
    ]
    backup_data = json.dumps(data, ensure_ascii=False, indent=2)

    return render(
        request,
        "building_backup.html",
        {"backup_data": backup_data},
    )



@login_required
def group_backup(request):
    if request.method == "POST":
        groups = StudyGroup.objects.all()
        data = [
            {
                "id": g.pk,
                "name": g.name,
                "course": g.course,
                "semester": g.semester,
                "students_count": g.students_count,
                "is_active": g.is_active,
                "created_at": g.created_at.isoformat(),
                "updated_at": g.updated_at.isoformat(),
            }
            for g in groups
        ]
        json_data = json.dumps(data, ensure_ascii=False, indent=2)

        response = HttpResponse(json_data, content_type="application/json")
        response["Content-Disposition"] = 'attachment; filename="groups_backup.json"'
        return response

    # GET — показываем страницу
    groups = StudyGroup.objects.all()
    data = [
        {
            "id": g.pk,
            "name": g.name,
            "course": g.course,
            "semester": g.semester,
            "students_count": g.students_count,
            "is_active": g.is_active,
            "created_at": g.created_at.isoformat(),
            "updated_at": g.updated_at.isoformat(),
        }
        for g in groups
    ]
    backup_data = json.dumps(data, ensure_ascii=False, indent=2)

    return render(
        request,
        "group_backup.html",
        {"backup_data": backup_data},
    )



@login_required
def discipline_backup(request):
    if request.method == "POST":
        disciplines = Discipline.objects.all()
        data = [
            {
                "id": d.pk,
                "name": d.name,
                "short_name": d.short_name,
                "description": d.description,
                "hours": d.hours,
                "semester": d.semester,
                "is_active": d.is_active,
                "created_at": d.created_at.isoformat(),
                "updated_at": d.updated_at.isoformat(),
            }
            for d in disciplines
        ]
        json_data = json.dumps(data, ensure_ascii=False, indent=2)

        response = HttpResponse(json_data, content_type="application/json")
        response["Content-Disposition"] = 'attachment; filename="disciplines_backup.json"'
        return response

    # GET — показываем страницу
    disciplines = Discipline.objects.all()
    data = [
        {
            "id": d.pk,
            "name": d.name,
            "short_name": d.short_name,
            "description": d.description,
            "hours": d.hours,
            "semester": d.semester,
            "is_active": d.is_active,
            "created_at": d.created_at.isoformat(),
            "updated_at": d.updated_at.isoformat(),
        }
        for d in disciplines
    ]
    backup_data = json.dumps(data, ensure_ascii=False, indent=2)

    return render(
        request,
        "discipline_backup.html",
        {"backup_data": backup_data},
    )



def is_admin_or_employee(user):
    return user.is_authenticated and user.role in ['admin', 'employee']


@login_required
@user_passes_test(is_admin_or_employee)
def api_teachers_list(request):
    """API‑подобная страница: список и создание преподавателей."""
    teachers = User.objects.filter(role='teacher').order_by('last_name', 'first_name')
    disciplines = Discipline.objects.filter(is_active=True).order_by('name')
    groups = StudyGroup.objects.filter(is_active=True).order_by('course', 'name')

    if request.method == 'POST':
        last_name = request.POST.get('last_name', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        patronymic = request.POST.get('patronymic', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        status = request.POST.get('status', 'pending')

        if not all([last_name, first_name, email]):
            messages.error(request, 'Заполните обязательные поля: фамилия, имя, email.')
        else:
            try:
                user = User.objects.create_user(
                    email=email,
                    first_name=first_name,
                    last_name=last_name,
                    patronymic=patronymic,
                    phone=phone,
                    role='teacher',
                    status=status,
                    is_confirmed=True,
                )
                messages.success(request, f'Преподаватель «{user.full_name}» создан.')
                return redirect('api_teachers_list')
            except Exception as e:
                messages.error(request, f'Ошибка при создании преподавателя: {str(e)}')

    return render(request, 'api_teachers.html', {
        'teachers': teachers,
        'disciplines': disciplines,
        'groups': groups,
    })


@login_required
@user_passes_test(is_admin_or_employee)
def api_teacher_edit(request, pk):
    """Редактирование преподавателя через API‑подобный интерфейс."""
    teacher = get_object_or_404(User, pk=pk, role='teacher')

    if request.method == 'POST':
        last_name = request.POST.get('last_name', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        patronymic = request.POST.get('patronymic', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        status = request.POST.get('status', 'pending')

        if not all([last_name, first_name, email]):
            messages.error(request, 'Заполните обязательные поля: фамилия, имя, email.')
        else:
            try:
                teacher.last_name = last_name
                teacher.first_name = first_name
                teacher.patronymic = patronymic
                teacher.email = email
                teacher.phone = phone
                teacher.status = status
                teacher.save()
                messages.success(request, f'Преподаватель «{teacher.full_name}» обновлён.')
                return redirect('api_teachers_list')
            except Exception as e:
                messages.error(request, f'Ошибка при сохранении преподавателя: {str(e)}')

    return render(request, 'api_teacher_edit.html', {'teacher': teacher})


@login_required
@user_passes_test(is_admin_or_employee)
def api_teacher_delete(request, pk):
    """Удаление преподавателя через API‑подобный интерфейс."""
    teacher = get_object_or_404(User, pk=pk, role='teacher')

    if request.method == 'POST':
        full_name = teacher.full_name
        teacher.delete()
        messages.success(request, f'Преподаватель «{full_name}» удалён.')
        return redirect('api_teachers_list')

    return render(request, 'api_teacher_confirm_delete.html', {'teacher': teacher})



@login_required
@user_passes_test(is_admin_or_employee)
def api_classrooms_list(request):
    """API‑подобная страница: список и создание аудиторий."""
    classrooms = Classroom.objects.select_related('building').order_by('building__name', 'floor', 'number')
    buildings = Building.objects.filter(is_active=True).order_by('name')

    if request.method == 'POST':
        number = request.POST.get('number')
        building_id = request.POST.get('building')
        floor = request.POST.get('floor')
        capacity = request.POST.get('capacity')
        capacity_type = request.POST.get('capacity_type', 'medium')
        equipment = request.POST.get('equipment', '').strip()
        is_active = request.POST.get('is_active', '1') == '1'

        if not all([number, building_id, floor, capacity]):
            messages.error(request, 'Заполните обязательные поля: номер, корпус, этаж, вместимость.')
        else:
            try:
                building = Building.objects.get(pk=building_id, is_active=True)
                floor = int(floor)
                capacity = int(capacity)
                if floor < 1 or capacity < 1:
                    raise ValueError()
            except (ValueError, TypeError, Building.DoesNotExist):
                messages.error(request, 'Проверьте корректность корпуса, этажа и вместимости.')
            else:
                classroom = Classroom.objects.create(
                    number=number,
                    building=building,
                    floor=floor,
                    capacity=capacity,
                    capacity_type=capacity_type,
                    equipment=equipment,
                    is_active=is_active,
                )
                messages.success(request, f'Аудитория «{classroom.number}» создана.')
                return redirect('api_classrooms_list')

    return render(request, 'api_classrooms.html', {
        'classrooms': classrooms,
        'buildings': buildings,
    })


@login_required
@user_passes_test(is_admin_or_employee)
def api_classroom_edit(request, pk):
    """Редактирование аудитории через API‑подобный интерфейс."""
    classroom = get_object_or_404(Classroom, pk=pk)
    buildings = Building.objects.filter(is_active=True).order_by('name')

    if request.method == 'POST':
        number = request.POST.get('number')
        building_id = request.POST.get('building')
        floor = request.POST.get('floor')
        capacity = request.POST.get('capacity')
        capacity_type = request.POST.get('capacity_type', 'medium')
        equipment = request.POST.get('equipment', '').strip()
        is_active = request.POST.get('is_active', '1') == '1'

        if not all([number, building_id, floor, capacity]):
            messages.error(request, 'Заполните обязательные поля: номер, корпус, этаж, вместимость.')
        else:
            try:
                building = Building.objects.get(pk=building_id, is_active=True)
                floor = int(floor)
                capacity = int(capacity)
                if floor < 1 or capacity < 1:
                    raise ValueError()
            except (ValueError, TypeError, Building.DoesNotExist):
                messages.error(request, 'Проверьте корректность корпуса, этажа и вместимости.')
            else:
                classroom.number = number
                classroom.building = building
                classroom.floor = floor
                classroom.capacity = capacity
                classroom.capacity_type = capacity_type
                classroom.equipment = equipment
                classroom.is_active = is_active
                classroom.save()
                messages.success(request, f'Аудитория «{classroom.number}» обновлена.')
                return redirect('api_classrooms_list')

    return render(request, 'api_classroom_edit.html', {
        'classroom': classroom,
        'buildings': buildings,
    })


@login_required
@user_passes_test(is_admin_or_employee)
def api_classroom_delete(request, pk):
    """Удаление аудитории через API‑подобный интерфейс."""
    classroom = get_object_or_404(Classroom, pk=pk)

    if request.method == 'POST':
        number = classroom.number
        classroom.delete()
        messages.success(request, f'Аудитория «{number}» удалена.')
        return redirect('api_classrooms_list')

    return render(request, 'api_classroom_confirm_delete.html', {'classroom': classroom})



@login_required
@user_passes_test(is_admin_or_employee)
def api_buildings_list(request):
    """API‑подобная страница: список и создание корпусов."""
    buildings = Building.objects.annotate(
        classrooms_count=Count('classrooms')
    ).order_by('name')

    if request.method == 'POST':
        name = request.POST.get('name')
        short_name = request.POST.get('short_name', '').strip()
        floors_count = request.POST.get('floors_count')
        address = request.POST.get('address', '').strip()
        description = request.POST.get('description', '').strip()
        is_active = request.POST.get('is_active', '1') == '1'

        if not all([name, floors_count]):
            messages.error(request, 'Заполните обязательные поля: название и этажи.')
        else:
            try:
                floors_count = int(floors_count)
                if floors_count < 1:
                    raise ValueError()
            except (ValueError, TypeError):
                messages.error(request, 'Количество этажей должно быть положительным целым числом.')
            else:
                building = Building.objects.create(
                    name=name,
                    short_name=short_name,
                    floors_count=floors_count,
                    address=address,
                    description=description,
                    is_active=is_active,
                )
                messages.success(request, f'Корпус «{building.name}» создан.')
                return redirect('api_buildings_list')

    return render(request, 'api_buildings.html', {'buildings': buildings})


@login_required
@user_passes_test(is_admin_or_employee)
def api_building_edit(request, pk):
    """Редактирование корпуса через API‑подобный интерфейс."""
    building = get_object_or_404(Building, pk=pk)

    if request.method == 'POST':
        name = request.POST.get('name')
        short_name = request.POST.get('short_name', '').strip()
        floors_count = request.POST.get('floors_count')
        address = request.POST.get('address', '').strip()
        description = request.POST.get('description', '').strip()
        is_active = request.POST.get('is_active', '1') == '1'

        if not all([name, floors_count]):
            messages.error(request, 'Заполните обязательные поля: название и этажи.')
        else:
            try:
                floors_count = int(floors_count)
                if floors_count < 1:
                    raise ValueError()
            except (ValueError, TypeError):
                messages.error(request, 'Количество этажей должно быть положительным целым числом.')
            else:
                building.name = name
                building.short_name = short_name
                building.floors_count = floors_count
                building.address = address
                building.description = description
                building.is_active = is_active
                building.save()
                messages.success(request, f'Корпус «{building.name}» обновлён.')
                return redirect('api_buildings_list')

    return render(request, 'api_building_edit.html', {'building': building})


@login_required
@user_passes_test(is_admin_or_employee)
def api_building_delete(request, pk):
    """Удаление корпуса через API‑подобный интерфейс."""
    building = get_object_or_404(Building, pk=pk)

    if request.method == 'POST':
        name = building.name
        building.delete()
        messages.success(request, f'Корпус «{name}» удалён.')
        return redirect('api_buildings_list')

    return render(request, 'api_building_confirm_delete.html', {'building': building})



@login_required
@user_passes_test(is_admin_or_employee)
def api_groups_list(request):
    """API‑подобная страница: список и создание групп."""
    groups = StudyGroup.objects.all().order_by('name')

    if request.method == 'POST':
        name = request.POST.get('name')
        course = request.POST.get('course')
        semester = request.POST.get('semester')
        students_count = request.POST.get('students_count')
        is_active = request.POST.get('is_active', '1') == '1'

        if not all([name, course, semester]):
            messages.error(request, 'Заполните обязательные поля: название, курс, семестр.')
        else:
            try:
                students_count = int(students_count) if students_count else 0
                if students_count < 0:
                    raise ValueError()
            except (ValueError, TypeError):
                messages.error(request, 'Количество студентов должно быть неотрицательным целым числом.')
            else:
                group = StudyGroup.objects.create(
                    name=name,
                    course=course,
                    semester=semester,
                    students_count=students_count,
                    is_active=is_active,
                )
                messages.success(request, f'Группа «{group.name}» создана.')
                return redirect('api_groups_list')

    return render(request, 'api_groups.html', {'groups': groups})


@login_required
@user_passes_test(is_admin_or_employee)
def api_group_edit(request, pk):
    """Редактирование группы через API‑подобный интерфейс."""
    group = get_object_or_404(StudyGroup, pk=pk)

    if request.method == 'POST':
        name = request.POST.get('name')
        course = request.POST.get('course')
        semester = request.POST.get('semester')
        students_count = request.POST.get('students_count')
        is_active = request.POST.get('is_active', '1') == '1'

        if not all([name, course, semester]):
            messages.error(request, 'Заполните обязательные поля: название, курс, семестр.')
        else:
            try:
                students_count = int(students_count) if students_count else 0
                if students_count < 0:
                    raise ValueError()
            except (ValueError, TypeError):
                messages.error(request, 'Количество студентов должно быть неотрицательным целым числом.')
            else:
                group.name = name
                group.course = course
                group.semester = semester
                group.students_count = students_count
                group.is_active = is_active
                group.save()
                messages.success(request, f'Группа «{group.name}» обновлена.')
                return redirect('api_groups_list')

    return render(request, 'api_group_edit.html', {'group': group})


@login_required
@user_passes_test(is_admin_or_employee)
def api_group_delete(request, pk):
    """Удаление группы через API‑подобный интерфейс."""
    group = get_object_or_404(StudyGroup, pk=pk)

    if request.method == 'POST':
        name = group.name
        group.delete()
        messages.success(request, f'Группа «{name}» удалена.')
        return redirect('api_groups_list')

    return render(request, 'api_group_confirm_delete.html', {'group': group})



@login_required
@user_passes_test(is_admin_or_employee)
def api_disciplines_list(request):
    """API‑подобная страница: список и создание дисциплин."""
    disciplines = Discipline.objects.all().order_by('name')

    if request.method == 'POST':
        name = request.POST.get('name')
        short_name = request.POST.get('short_name', '').strip()
        description = request.POST.get('description', '')
        hours = request.POST.get('hours')
        semester = request.POST.get('semester')
        is_active = request.POST.get('is_active', '1') == '1'

        if not all([name, hours, semester]):
            messages.error(request, 'Заполните обязательные поля: название, часы, семестр.')
        else:
            try:
                hours = int(hours)
                if hours < 0:
                    raise ValueError()
            except (ValueError, TypeError):
                messages.error(request, 'Часы должны быть неотрицательным целым числом.')
            else:
                discipline = Discipline.objects.create(
                    name=name,
                    short_name=short_name,
                    description=description,
                    hours=hours,
                    semester=semester,
                    is_active=is_active,
                )
                messages.success(request, f'Дисциплина «{discipline.name}» создана.')
                return redirect('api_disciplines_list')

    return render(request, 'api_disciplines.html', {'disciplines': disciplines})


@login_required
@user_passes_test(is_admin_or_employee)
def api_discipline_edit(request, pk):
    """Редактирование дисциплины через API‑подобный интерфейс."""
    discipline = get_object_or_404(Discipline, pk=pk)

    if request.method == 'POST':
        name = request.POST.get('name')
        short_name = request.POST.get('short_name', '').strip()
        description = request.POST.get('description', '')
        hours = request.POST.get('hours')
        semester = request.POST.get('semester')
        is_active = request.POST.get('is_active', '1') == '1'

        if not all([name, hours, semester]):
            messages.error(request, 'Заполните обязательные поля: название, часы, семестр.')
        else:
            try:
                hours = int(hours)
                if hours < 0:
                    raise ValueError()
            except (ValueError, TypeError):
                messages.error(request, 'Часы должны быть неотрицательным целым числом.')
            else:
                discipline.name = name
                discipline.short_name = short_name
                discipline.description = description
                discipline.hours = hours
                discipline.semester = semester
                discipline.is_active = is_active
                discipline.save()
                messages.success(request, f'Дисциплина «{discipline.name}» обновлена.')
                return redirect('api_disciplines_list')

    return render(request, 'api_discipline_edit.html', {'discipline': discipline})


@login_required
@user_passes_test(is_admin_or_employee)
def api_discipline_delete(request, pk):
    """Удаление дисциплины через API‑подобный интерфейс."""
    discipline = get_object_or_404(Discipline, pk=pk)

    if request.method == 'POST':
        name = discipline.name
        discipline.delete()
        messages.success(request, f'Дисциплина «{name}» удалена.')
        return redirect('api_disciplines_list')

    return render(request, 'api_discipline_confirm_delete.html', {'discipline': discipline})


@login_required
@user_passes_test(is_admin_or_employee)
def api_users_list(request):
    """API‑подобная страница: список и создание пользователей."""
    users = User.objects.all().order_by('email')

    if request.method == 'POST':
        email = request.POST.get('email')
        last_name = request.POST.get('last_name')
        first_name = request.POST.get('first_name')
        patronymic = request.POST.get('patronymic', '')
        codeword = request.POST.get('codeword', '')  # Новое поле
        role = request.POST.get('role')
        phone = request.POST.get('phone', '')
        password = request.POST.get('password')
        status = request.POST.get('status', 'pending')

        if not all([email, last_name, first_name, role, password]):
            messages.error(request, 'Заполните обязательные поля: email, ФИО, роль, пароль.')
        else:
            try:
                user = User.objects.create_user(
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                    patronymic=patronymic,
                    codeword=codeword,  # Сохраняем кодовое слово
                    role=role,
                    phone=phone,
                    status=status,
                )
                messages.success(request, f'Пользователь {user.email} создан.')
            except Exception as e:
                messages.error(request, f'Ошибка при создании пользователя: {e}')

        return redirect('api_users_list')

    return render(request, 'api_users.html', {'users': users})


@login_required
@user_passes_test(is_admin_or_employee)
def api_user_edit(request, pk):
    """Редактирование пользователя через API‑подобный интерфейс."""
    user = get_object_or_404(User, pk=pk)

    if request.method == 'POST':
        last_name = request.POST.get('last_name')
        first_name = request.POST.get('first_name')
        patronymic = request.POST.get('patronymic', '')
        role = request.POST.get('role')
        phone = request.POST.get('phone', '')
        status = request.POST.get('status')

        if not all([last_name, first_name, role]):
            messages.error(request, 'Заполните обязательные поля: ФИО и роль.')
        else:
            user.last_name = last_name
            user.first_name = first_name
            user.patronymic = patronymic
            user.role = role
            user.phone = phone
            user.status = status
            user.save()
            messages.success(request, f'Пользователь {user.email} обновлён.')
            return redirect('api_users_list')

    return render(request, 'api_user_edit.html', {'user': user})


@login_required
@user_passes_test(is_admin_or_employee)
def api_user_delete(request, pk):
    """Удаление пользователя через API‑подобный интерфейс."""
    user = get_object_or_404(User, pk=pk)

    if request.method == 'POST':
        user.delete()
        messages.success(request, 'Пользователь удалён.')
        return redirect('api_users_list')

    return render(request, 'api_user_confirm_delete.html', {'user': user})

@login_required
@user_passes_test(is_admin_or_employee)
def teacher_assignment_create(request):
    if request.method == 'POST':
        form = TeacherAssignmentForm(request.POST)
        if form.is_valid():
            assignment = form.save()

            UserAction.objects.create(
                user=request.user,
                action='create_teacher_assignment',
                target=f"{assignment.get_teacher_name()} → {assignment.discipline.name} ({assignment.group})",
                details=f"Назначен преподаватель {assignment.get_teacher_name()} по дисциплине {assignment.discipline.name} для группы {assignment.group}"
            )

            messages.success(
                request,
                f'✅ Назначение создано!<br>'
                f'<strong>{assignment.get_teacher_name()}</strong> → '
                f'<strong>{assignment.discipline.name}</strong> ({assignment.group})<br>'
                f'{assignment.hours_per_week}ч/нед • {assignment.get_semester_display()}'
            )
            return redirect('teachers_list')
    else:
        form = TeacherAssignmentForm()

    return render(request, 'admin/teacher_assignment_form.html', {'form': form})

@login_required
@user_passes_test(is_admin_or_employee)
def teachers_list(request):
    total_teachers = User.objects.filter(role='teacher', status='active', is_active=True).count()
    
    assignments = TeacherAssignment.objects.select_related(
        'teacher', 'discipline', 'group'
    ).filter(is_active=True).order_by('-created_at')
    
    total_hours = assignments.aggregate(total=Sum('hours_per_week'))['total'] or 0
    unique_disciplines = assignments.values('discipline').distinct().count()
    
    teachers_with_load = (
        User.objects.filter(role='teacher', status='active', is_active=True)
        .annotate(
            load_count=Count('teacher_assignments', filter=Q(teacher_assignments__is_active=True))
        )
        .order_by('-load_count', 'last_name')
    )
    
    context = {
        'total_teachers': total_teachers,
        'assignments': assignments,
        'total_hours': total_hours,
        'unique_disciplines': unique_disciplines,
        'teachers_with_load': teachers_with_load,
    }
    return render(request, 'admin/teachers_list.html', context)

@login_required
@user_passes_test(is_admin_or_employee)
def teacher_assignment_delete(request, pk):
    assignment = get_object_or_404(TeacherAssignment, pk=pk)

    if request.method == 'POST':
        UserAction.objects.create(
            user=request.user,
            action='delete_teacher_assignment',
            target=f"{assignment.get_teacher_name()} → {assignment.discipline.name} ({assignment.group})",
            details=f"Удалено назначение преподавателя {assignment.get_teacher_name()} по дисциплине {assignment.discipline.name} для группы {assignment.group}"
        )

        assignment.is_active = False
        assignment.save()
        messages.success(
            request,
            f'✅ Назначение деактивировано<br>'
            f'<strong>{assignment.get_teacher_name()}</strong> → '
            f'{assignment.discipline.name} ({assignment.group})'
        )
        return redirect('teachers_list')

    return render(request, 'admin/teacher_assignment_confirm_delete.html', {
        'assignment': assignment
    })


@login_required
def buildings_list(request):
    buildings = Building.objects.all().annotate(
        classrooms_count=Count('classrooms', filter=Q(classrooms__is_active=True))
    ).order_by('-is_active', 'name')  # Сначала активные, потом неактивные
    active_buildings = buildings.filter(is_active=True)
    inactive_buildings = buildings.filter(is_active=False)
    
    context = {
        'section': 'buildings',
        'buildings': buildings,
        'active_buildings': active_buildings,
        'inactive_buildings': inactive_buildings,
        'total_buildings': buildings.count(),
        'active_buildings_count': active_buildings.count(),
        'inactive_buildings_count': inactive_buildings.count(),
        'total_classrooms': Classroom.objects.filter(is_active=True).count()
    }
    return render(request, 'buildings_list.html', context)


@login_required
def buildings_create(request):
    if request.method == 'POST':
        form = BuildingForm(request.POST)
        if form.is_valid():
            building = form.save()

            UserAction.objects.create(
                user=request.user,
                action='create_building',
                target=building.name,
                details=f"Создан корпус {building.name} ({building.short_name or ''})"
            )

            messages.success(request, 'Корпус успешно создан!')
            return redirect('buildings_list')
    else:
        form = BuildingForm()
    return render(request, 'building_form.html', {'form': form, 'section': 'buildings'})


@login_required
def buildings_edit(request, pk):
    building = get_object_or_404(Building, pk=pk)
    if request.method == 'POST':
        form = BuildingForm(request.POST, instance=building)
        if form.is_valid():
            old_name = building.name
            form.save()

            UserAction.objects.create(
                user=request.user,
                action='edit_building',
                target=building.name,
                details=f"Обновлён корпус {old_name} → {building.name}"
            )

            messages.success(request, 'Корпус обновлен!')
            return redirect('buildings_list')
    else:
        form = BuildingForm(instance=building)
    return render(request, 'building_form.html', {'form': form, 'building': building, 'section': 'buildings'})


@login_required
def buildings_delete(request, pk):
    building = get_object_or_404(Building, pk=pk)
    if request.method == 'POST':
        UserAction.objects.create(
            user=request.user,
            action='delete_building',
            target=building.name,
            details=f"Корпус {building.name} деактивирован"
        )

        building.is_active = False
        building.save()
        messages.success(request, 'Корпус деактивирован!')
        return redirect('buildings_list')
    return render(request, 'building_confirm_delete.html', {'building': building})


@login_required
def buildings_toggle(request, pk):
    building = get_object_or_404(Building, pk=pk)
    was_active = building.is_active
    building.is_active = not building.is_active
    building.save()

    action = 'активирован' if building.is_active else 'деактивирован'
    UserAction.objects.create(
        user=request.user,
        action='toggle_building',
        target=building.name,
        details=f"Корпус {building.name} {action} (был {'активен' if was_active else 'неактивен'})"
    )

    messages.success(request, f'Корпус {"активирован" if building.is_active else "деактивирован"}!')
    return redirect('buildings_list')


@login_required
def classrooms_list(request):
    classrooms = Classroom.objects.all().select_related('building').order_by('-is_active', 'building__name', 'floor', 'number')
    active_classrooms = classrooms.filter(is_active=True)
    inactive_classrooms = classrooms.filter(is_active=False)
    
    context = {
        'section': 'classrooms',
        'classrooms': classrooms,
        'active_classrooms': active_classrooms,
        'inactive_classrooms': inactive_classrooms,
        'total_classrooms': classrooms.count(),
        'active_classrooms_count': active_classrooms.count(),
        'inactive_classrooms_count': inactive_classrooms.count()
    }
    return render(request, 'classrooms_list.html', context)


@login_required
def classrooms_create(request):
    if request.method == 'POST':
        form = ClassroomForm(request.POST)
        if form.is_valid():
            classroom = form.save(commit=False)
            classroom.building = get_object_or_404(Building, pk=request.POST.get('building_id'))
            classroom.save()

            UserAction.objects.create(
                user=request.user,
                action='create_classroom',
                target=f"{classroom.building.name} {classroom.number}",
                details=f"Создана аудитория {classroom.building.name} {classroom.number} (этаж {classroom.floor})"
            )

            messages.success(request, 'Аудитория создана!')
            return redirect('classrooms_list')
    else:
        form = ClassroomForm()
    buildings = Building.objects.filter(is_active=True)
    return render(request, 'classroom_form.html', {'form': form, 'buildings': buildings, 'section': 'classrooms'})


@login_required
def classrooms_edit(request, pk):
    classroom = get_object_or_404(Classroom, pk=pk)
    if request.method == 'POST':
        form = ClassroomForm(request.POST, instance=classroom)
        if form.is_valid():
            old_number = classroom.number
            form.save()

            UserAction.objects.create(
                user=request.user,
                action='edit_classroom',
                target=f"{classroom.building.name} {classroom.number}",
                details=f"Обновлена аудитория {classroom.building.name} {old_number} → {classroom.number}"
            )

            messages.success(request, 'Аудитория обновлена!')
            return redirect('classrooms_list')
    else:
        form = ClassroomForm(instance=classroom)
    buildings = Building.objects.all()
    return render(request, 'classroom_form.html', {'form': form, 'buildings': buildings, 'classroom': classroom, 'section': 'classrooms'})


@login_required
def classrooms_delete(request, pk):
    classroom = get_object_or_404(Classroom, pk=pk)
    if request.method == 'POST':
        UserAction.objects.create(
            user=request.user,
            action='delete_classroom',
            target=f"{classroom.building.name} {classroom.number}",
            details=f"Аудитория {classroom.building.name} {classroom.number} деактивирована"
        )

        classroom.is_active = False
        classroom.save()
        messages.success(request, 'Аудитория деактивирована!')
        return redirect('classrooms_list')
    return render(request, 'classroom_confirm_delete.html', {'classroom': classroom})


@login_required
def classrooms_toggle(request, pk):
    classroom = get_object_or_404(Classroom, pk=pk)
    was_active = classroom.is_active
    classroom.is_active = not classroom.is_active
    classroom.save()

    action = 'активирована' if classroom.is_active else 'деактивирована'
    UserAction.objects.create(
        user=request.user,
        action='toggle_classroom',
        target=f"{classroom.building.name} {classroom.number}",
        details=f"Аудитория {classroom.building.name} {classroom.number} {action} (была {'активна' if was_active else 'неактивна'})"
    )

    messages.success(request, f'Аудитория {"активирована" if classroom.is_active else "деактивирована"}!')
    return redirect('classrooms_list')


@login_required
def buildings_audiences(request):
    """Главная страница управления корпусами и аудиториями"""
    buildings_count = Building.objects.count()  # Все корпуса
    classrooms_count = Classroom.objects.count()  # Все аудитории (помещения)
    
    context = {
        'buildings_count': buildings_count,
        'classrooms_count': classrooms_count,
        'total': classrooms_count  # ТОЛЬКО аудитории = помещения
    }
    return render(request, 'buildings_audiences.html', context)

@login_required
def disciplines_list(request):
    if request.user.role != 'admin':
        messages.error(request, 'У вас нет прав для просмотра этой страницы.')
        return redirect('dashboard')
    
    disciplines = Discipline.objects.all()
    disciplines_count = disciplines.count()
    
    # Фильтры поиска
    search = request.GET.get('search', '').strip()
    if search:
        disciplines = disciplines.filter(
            Q(name__icontains=search) |
            Q(short_name__icontains=search) |
            Q(description__icontains=search)
        )
    
    semester = request.GET.get('semester', '')
    if semester:
        disciplines = disciplines.filter(semester=semester)
    
    is_active = request.GET.get('is_active', '')
    if is_active:
        disciplines = disciplines.filter(is_active=(is_active == '1'))
    
    disciplines = disciplines.order_by('name')
    
    context = {
        'disciplines': disciplines,
        'disciplines_count': disciplines_count,
        'search': search,
        'semester': semester,
        'is_active': is_active,
    }
    return render(request, 'admin/disciplines_list.html', context)

@login_required
def discipline_create(request):
    if request.user.role != 'admin':
        messages.error(request, 'У вас нет прав для создания дисциплин.')
        return redirect('dashboard')

    if request.method == 'POST':
        form = DisciplineForm(request.POST)
        if form.is_valid():
            discipline = form.save()

            UserAction.objects.create(
                user=request.user,
                action='create_discipline',
                target=discipline.name,
                details=f"Создана дисциплина {discipline.name} ({discipline.get_semester_display()})"
            )

            messages.success(request, 'Дисциплина успешно создана.')
            return redirect('disciplines_list')
    else:
        form = DisciplineForm()

    return render(request, 'admin/discipline_form.html', {
        'form': form,
        'title': 'Создать дисциплину'
    })


@login_required
def discipline_edit(request, pk):
    if request.user.role != 'admin':
        messages.error(request, 'У вас нет прав для редактирования дисциплин.')
        return redirect('dashboard')

    discipline = get_object_or_404(Discipline, pk=pk)
    if request.method == 'POST':
        form = DisciplineForm(request.POST, instance=discipline)
        if form.is_valid():
            old_name = discipline.name
            old_semester = discipline.get_semester_display()
            form.save()

            UserAction.objects.create(
                user=request.user,
                action='edit_discipline',
                target=discipline.name,
                details=f"Обновлена дисциплина {old_name} → {discipline.name}, семестр: {old_semester} → {discipline.get_semester_display()}"
            )

            messages.success(request, 'Дисциплина успешно обновлена.')
            return redirect('disciplines_list')
    else:
        form = DisciplineForm(instance=discipline)

    return render(request, 'admin/discipline_form.html', {
        'form': form,
        'title': f'Редактировать: {discipline.name}',
        'discipline': discipline
    })


@login_required
def discipline_delete(request, pk):
    if request.user.role != 'admin':
        messages.error(request, 'У вас нет прав для удаления дисциплин.')
        return redirect('dashboard')

    discipline = get_object_or_404(Discipline, pk=pk)
    if request.method == 'POST':
        UserAction.objects.create(
            user=request.user,
            action='delete_discipline',
            target=discipline.name,
            details=f"Удалена дисциплина {discipline.name}"
        )

        discipline.delete()
        messages.success(request, 'Дисциплина удалена.')
        return redirect('disciplines_list')

    return render(request, 'admin/discipline_confirm_delete.html', {
        'discipline': discipline,
        'title': f'Удалить дисциплину: {discipline.name}'
    })


@login_required
def discipline_toggle(request, pk):
    if request.user.role != 'admin':
        messages.error(request, 'У вас нет прав для изменения статуса дисциплин.')
        return redirect('dashboard')

    discipline = get_object_or_404(Discipline, pk=pk)
    was_active = discipline.is_active
    discipline.is_active = not discipline.is_active
    discipline.save()

    action = 'активирована' if discipline.is_active else 'деактивирована'
    UserAction.objects.create(
        user=request.user,
        action='toggle_discipline',
        target=discipline.name,
        details=f"Дисциплина {discipline.name} {action} (была {'активна' if was_active else 'неактивна'})"
    )

    messages.success(request, f'Дисциплина "{discipline.name}" {action}.')
    return redirect('disciplines_list')


@login_required
def groups_list(request):
    if request.user.role != 'admin':
        messages.error(request, 'У вас нет прав для просмотра этой страницы.')
        return redirect('dashboard')
    
    groups = StudyGroup.objects.all()
    groups_count = groups.count()
    
    # Фильтры
    search = request.GET.get('search', '').strip()
    if search:
        groups = groups.filter(name__icontains=search)
    
    course = request.GET.get('course', '')
    if course:
        groups = groups.filter(course=course)
    
    semester = request.GET.get('semester', '')
    if semester:
        groups = groups.filter(semester=semester)
    
    is_active = request.GET.get('is_active', '')
    if is_active:
        groups = groups.filter(is_active=(is_active == '1'))
    
    groups = groups.order_by('course', 'name')
    
    context = {
        'groups': groups,
        'groups_count': groups_count,
        'search': search,
        'course': course,
        'semester': semester,
        'is_active': is_active,
    }
    return render(request, 'admin/groups_list.html', context)

@login_required
def group_create(request):
    if request.user.role != 'admin':
        messages.error(request, 'У вас нет прав для создания групп.')
        return redirect('dashboard')

    if request.method == 'POST':
        form = StudyGroupForm(request.POST)
        if form.is_valid():
            group = form.save()

            UserAction.objects.create(
                user=request.user,
                action='create_group',
                target=group.name,
                details=f"Создана группа {group.name} ({group.get_course_display()}, {group.get_semester_display()})"
            )

            messages.success(request, 'Группа успешно создана.')
            return redirect('groups_list')
    else:
        form = StudyGroupForm()

    return render(request, 'admin/group_form.html', {
        'form': form,
        'title': 'Создать группу'
    })


@login_required
def group_edit(request, pk):
    if request.user.role != 'admin':
        messages.error(request, 'У вас нет прав для редактирования групп.')
        return redirect('dashboard')

    group = get_object_or_404(StudyGroup, pk=pk)
    if request.method == 'POST':
        form = StudyGroupForm(request.POST, instance=group)
        if form.is_valid():
            old_name = group.name
            form.save()

            UserAction.objects.create(
                user=request.user,
                action='edit_group',
                target=group.name,
                details=f"Обновлена группа {old_name} → {group.name}"
            )

            messages.success(request, 'Группа успешно обновлена.')
            return redirect('groups_list')
    else:
        form = StudyGroupForm(instance=group)

    return render(request, 'admin/group_form.html', {
        'form': form,
        'title': f'Редактировать: {group}',
        'group': group
    })


@login_required
def group_delete(request, pk):
    if request.user.role != 'admin':
        messages.error(request, 'У вас нет прав для удаления групп.')
        return redirect('dashboard')

    group = get_object_or_404(StudyGroup, pk=pk)
    if request.method == 'POST':
        UserAction.objects.create(
            user=request.user,
            action='delete_group',
            target=group.name,
            details=f"Удалена группа {group.name}"
        )

        group.delete()
        messages.success(request, 'Группа удалена.')
        return redirect('groups_list')

    return render(request, 'admin/group_confirm_delete.html', {
        'group': group,
        'title': f'Удалить группу: {group}'
    })


@login_required
def group_toggle(request, pk):
    if request.user.role != 'admin':
        messages.error(request, 'У вас нет прав для изменения статуса групп.')
        return redirect('dashboard')

    group = get_object_or_404(StudyGroup, pk=pk)
    was_active = group.is_active
    group.is_active = not group.is_active
    group.save()

    action = 'активирована' if group.is_active else 'деактивирована'
    UserAction.objects.create(
        user=request.user,
        action='toggle_group',
        target=group.name,
        details=f"Группа {group.name} {action} (была {'активна' if was_active else 'неактивна'})"
    )

    messages.success(request, f'Группа "{group}" {action}.')
    return redirect('groups_list')


def home(request):
    return render(request, 'home.html')

def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, 'Заявка на регистрацию отправлена! Ожидайте одобрения администратора.')
            return redirect('login')
        else:
            messages.error(request, 'Ошибка при регистрации. Проверьте введённые данные.')
    else:
        form = RegisterForm()
    return render(request, 'registration/register.html', {'form': form})

def user_login(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            user.last_login = timezone.now()
            user.save()

            UserAction.objects.create(
                user=user,
                action='login',
                target=user.email,
                details=f"Вход пользователя {user.full_name}"
            )

            if not user.is_confirmed or user.status != 'active':
                messages.warning(request,
                    f'Добро пожаловать, {user.first_name}! '
                    f'Ваша заявка ожидает подтверждения администратором. '
                    f'Вы можете просматривать свою панель управления.'
                )

            return redirect('dashboard')
        else:
            # ✅ НОВОЕ: Сообщение об ошибке при неверном логине/пароле
            messages.error(request, 'Данного пользователя не существует или неверный пароль.')
    else:
        form = LoginForm()
    
    return render(request, 'registration/login.html', {'form': form})


def user_logout(request):
    if request.user.is_authenticated:
        UserAction.objects.create(
            user=request.user,
            action='logout',
            target=request.user.email,
            details=f"Выход пользователя {request.user.full_name}"
        )

    logout(request)
    return redirect('login')

@login_required
def users_list(request):
    if request.user.role != 'admin':
        messages.error(request, 'У вас нет прав для просмотра этой страницы.')
        return redirect('dashboard')
    
    # Получаем всех пользователей
    users = User.objects.all()
    users_count = users.count()

    # Фильтры поиска
    search = request.GET.get('search', '').strip()
    if search:
        users = users.filter(
            Q(email__icontains=search) |
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search) |
            Q(patronymic__icontains=search)
        )

    role = request.GET.get('role', '')
    if role:
        users = users.filter(role=role)

    status = request.GET.get('status', '')
    if status:
        users = users.filter(status=status)

    users = users.order_by('-registration_date')

    # Подсчет статистики ТОЛЬКО АКТИВНЫХ пользователей (pending НЕ считаются)
    active_users = User.objects.filter(status='active')
    admins_count = active_users.filter(role='admin').count()
    employees_count = active_users.filter(role='employee').count()
    teachers_count = active_users.filter(role='teacher').count()
    active_users_count = active_users.count()

    # Тренды (примерные значения, можно заменить на реальную логику)
    admins_count_trend = 12
    employees_count_trend = 8
    teachers_count_trend = 15
    active_users_trend = 10

    context = {
        'users': users,
        'users_count': users_count,
        'admins_count': admins_count,
        'employees_count': employees_count,
        'teachers_count': teachers_count,
        'active_users_count': active_users_count,
        'admins_count_trend': admins_count_trend,
        'employees_count_trend': employees_count_trend,
        'teachers_count_trend': teachers_count_trend,
        'active_users_trend': active_users_trend,
    }
    return render(request, 'admin/users_list.html', context)

@login_required
def user_create(request):
    if request.user.role != 'admin':
        messages.error(request, 'У вас нет прав для создания пользователей.')
        return redirect('dashboard')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Админ создает сразу активного пользователя
            user.is_confirmed = True
            user.status = 'active'
            user.save()

            UserAction.objects.create(
                user=request.user,
                action='create_user',
                target=user.email,
                details=f"Создан пользователь {user.full_name} (роль: {user.get_role_display()})"
            )

            messages.success(request, 'Пользователь успешно создан.')
            return redirect('users_list')
        else:
            messages.error(request, 'Ошибка при создании пользователя.')
    else:
        form = RegisterForm()
    return render(request, 'admin/user_form.html', {
        'form': form,
        'title': 'Создать пользователя'
    })


@login_required
def user_edit(request, pk):
    if request.user.role != 'admin':
        messages.error(request, 'У вас нет прав для редактирования пользователей.')
        return redirect('dashboard')

    user = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        form = RegisterForm(request.POST, initial={
            'first_name': user.first_name,
            'last_name': user.last_name,
            'patronymic': user.patronymic,
            'email': user.email,
            'role': user.role,
            'phone': user.phone,
        })
        if form.is_valid():
            old_role = user.role
            user.first_name = form.cleaned_data['first_name']
            user.last_name = form.cleaned_data['last_name']
            user.patronymic = form.cleaned_data['patronymic']
            user.email = form.cleaned_data['email']
            user.role = form.cleaned_data['role']
            user.phone = form.cleaned_data['phone']
            if form.cleaned_data.get('password'):
                user.set_password(form.cleaned_data['password'])
            user.save()

            UserAction.objects.create(
                user=request.user,
                action='edit_user',
                target=user.email,
                details=f"Обновлён пользователь {user.full_name} (роль: {old_role} → {user.get_role_display()})"
            )

            messages.success(request, 'Пользователь успешно обновлён.')
            return redirect('users_list')
        else:
            messages.error(request, 'Ошибка при редактировании пользователя.')
    else:
        form = RegisterForm(initial={
            'first_name': user.first_name,
            'last_name': user.last_name,
            'patronymic': user.patronymic,
            'email': user.email,
            'role': user.role,
            'phone': user.phone,
        })
    return render(request, 'admin/user_form.html', {
        'form': form,
        'title': 'Редактировать пользователя',
        'user_obj': user
    })


@login_required
def user_delete(request, pk):
    if request.user.role != 'admin':
        messages.error(request, 'У вас нет прав для удаления пользователей.')
        return redirect('dashboard')

    user = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        UserAction.objects.create(
            user=request.user,
            action='delete_user',
            target=user.email,
            details=f"Удалён пользователь {user.full_name}"
        )

        user.delete()
        messages.success(request, 'Пользователь удалён.')
        return redirect('users_list')
    return render(request, 'admin/user_confirm_delete.html', {'user': user})


@login_required
def user_approve(request, pk):
    if request.user.role != 'admin':
        messages.error(request, 'У вас нет прав для одобрения заявок.')
        return redirect('dashboard')

    user = get_object_or_404(User, pk=pk)
    if user.status == 'pending':
        user.status = 'active'
        user.is_confirmed = True
        user.save()

        UserAction.objects.create(
            user=request.user,
            action='approve_user',
            target=user.email,
            details=f"Одобрена заявка пользователя {user.full_name}"
        )

        messages.success(request, f'Заявка пользователя {user.email} одобрена.')
    else:
        messages.warning(request, f'Заявка пользователя {user.email} уже обработана.')
    return redirect('users_list')


@login_required
def user_reject(request, pk):
    if request.user.role != 'admin':
        messages.error(request, 'У вас нет прав для отклонения заявок.')
        return redirect('dashboard')

    user = get_object_or_404(User, pk=pk)
    if user.status == 'pending':
        user.status = 'blocked'
        user.is_confirmed = False
        user.save()

        UserAction.objects.create(
            user=request.user,
            action='reject_user',
            target=user.email,
            details=f"Отклонена заявка пользователя {user.full_name}"
        )

        messages.success(request, f'Заявка пользователя {user.email} отклонена.')
    else:
        messages.warning(request, f'Заявка пользователя {user.email} уже обработана.')
    return redirect('users_list')


@login_required
def user_block(request, pk):
    if request.user.role != 'admin':
        messages.error(request, 'У вас нет прав для блокировки пользователей.')
        return redirect('dashboard')

    user = get_object_or_404(User, pk=pk)
    user.status = 'blocked'
    user.save()

    UserAction.objects.create(
        user=request.user,
        action='block_user',
        target=user.email,
        details=f"Пользователь {user.full_name} заблокирован"
    )

    messages.success(request, f'Пользователь {user.email} заблокирован.')
    return redirect('users_list')


@login_required
def user_unblock(request, pk):
    if request.user.role != 'admin':
        messages.error(request, 'У вас нет прав для разблокировки пользователей.')
        return redirect('dashboard')

    user = get_object_or_404(User, pk=pk)
    user.status = 'active'
    user.save()

    UserAction.objects.create(
        user=request.user,
        action='unblock_user',
        target=user.email,
        details=f"Пользователь {user.full_name} разблокирован"
    )

    messages.success(request, f'Пользователь {user.email} разблокирован.')
    return redirect('users_list')

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import login
from django.utils import timezone
from django.db import transaction
from django.core.exceptions import ValidationError
import logging

logger = logging.getLogger(__name__)

def password_reset_start(request):
    """Страница ввода email и кодового слова"""
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        codeword = request.POST.get('codeword', '').strip()
        
        # Валидация входных данных
        if not email or not codeword:
            messages.error(request, 'Заполните все поля.')
            return render(request, 'registration/password_reset_start.html')
        
        try:
            # Поиск пользователя с учетом регистра email
            user = User.objects.get(email__iexact=email, codeword=codeword)
            
            # Сохраняем в сессию
            request.session['reset_email'] = user.email
            request.session['reset_user_id'] = user.id
            request.session['reset_timestamp'] = timezone.now().isoformat()
            
            messages.success(request, f'Email {user.email} подтвержден. Установите новый пароль.')
            return redirect('password_reset_change')
            
        except User.DoesNotExist:
            logger.warning(f"Failed password reset attempt for email: {email}")
            messages.error(request, 'Неверный email или кодовое слово.')
        except Exception as e:
            logger.error(f"Password reset error: {str(e)}")
            messages.error(request, 'Произошла ошибка. Попробуйте позже.')
    
    return render(request, 'registration/password_reset_start.html')


def password_reset_change(request):
    """Страница смены пароля"""
    # Проверка сессии
    reset_email = request.session.get('reset_email')
    reset_user_id = request.session.get('reset_user_id')
    reset_timestamp = request.session.get('reset_timestamp')
    
    if not all([reset_email, reset_user_id]):
        messages.error(request, 'Сессия восстановления истекла. Начните заново.')
        # Очищаем сессию
        request.session.pop('reset_email', None)
        request.session.pop('reset_user_id', None)
        request.session.pop('reset_timestamp', None)
        return redirect('password_reset_start')
    
    # Проверка времени сессии (30 минут)
    try:
        session_time = timezone.datetime.fromisoformat(reset_timestamp)
        if timezone.now() - session_time > timezone.timedelta(minutes=30):
            messages.error(request, 'Сессия восстановления истекла. Начните заново.')
            request.session.pop('reset_email', None)
            request.session.pop('reset_user_id', None)
            request.session.pop('reset_timestamp', None)
            return redirect('password_reset_start')
    except:
        pass
    
    if request.method == 'POST':
        password = request.POST.get('password', '').strip()
        password_confirm = request.POST.get('password_confirm', '').strip()
        
        # Валидация пароля
        if not password:
            messages.error(request, 'Введите пароль.')
        elif password != password_confirm:
            messages.error(request, 'Пароли не совпадают.')
        elif len(password) < 8:
            messages.error(request, 'Пароль должен содержать минимум 8 символов.')
        elif not any(c.isdigit() for c in password):
            messages.error(request, 'Пароль должен содержать минимум одну цифру.')
        elif not any(c.isalpha() for c in password):
            messages.error(request, 'Пароль должен содержать минимум одну букву.')
        else:
            try:
                with transaction.atomic():
                    # Получаем пользователя с двойной проверкой
                    user = get_object_or_404(
                        User, 
                        id=reset_user_id, 
                        email=reset_email,
                        codeword__isnull=False
                    )
                    
                    # Обновляем пароль
                    user.set_password(password)
                    user.save(update_fields=['password'])
                    
                    # Авторизуем пользователя
                    login(request, user)
                    
                    # Логируем успешное восстановление
                    logger.info(f"Password reset successful for user: {user.email}")
                    
                    # Очищаем сессию
                    request.session.pop('reset_email', None)
                    request.session.pop('reset_user_id', None)
                    request.session.pop('reset_timestamp', None)
                    
                    messages.success(request, 'Пароль успешно изменен. Добро пожаловать!')
                    return redirect('dashboard')
                    
            except User.DoesNotExist:
                messages.error(request, 'Пользователь не найден. Сессия недействительна.')
                request.session.pop('reset_email', None)
                request.session.pop('reset_user_id', None)
                request.session.pop('reset_timestamp', None)
                return redirect('password_reset_start')
            except Exception as e:
                logger.error(f"Password change error: {str(e)}")
                messages.error(request, 'Произошла ошибка при смене пароля.')
        
        # При ошибке передаем email обратно в шаблон
        context = {'email': reset_email}
        return render(request, 'registration/password_reset_change.html', context)
    
    context = {'email': reset_email}
    return render(request, 'registration/password_reset_change.html', context)
