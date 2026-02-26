from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db import transaction
from django.contrib.auth import get_user_model

# ✅ UserManager для кастомного User
class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Email обязателен')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.status = extra_fields.get('status', 'pending')
        user.is_confirmed = False
        user.is_active = True
        user.codeword = extra_fields.get('codeword', '')
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', 'admin')
        extra_fields.setdefault('status', 'active')
        extra_fields.setdefault('is_confirmed', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('codeword', 'admin')

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self.create_user(email, password, **extra_fields)

# ✅ МОДЕЛЬ USER (перед всеми остальными моделями)
class User(AbstractBaseUser, PermissionsMixin):
    STATUS_CHOICES = [
        ('pending', 'Ожидает одобрения'),
        ('active', 'Активный'),
        ('blocked', 'Заблокированный')
    ]

    last_name = models.CharField('Фамилия', max_length=50)
    first_name = models.CharField('Имя', max_length=50)
    patronymic = models.CharField('Отчество', max_length=50, blank=True)
    email = models.EmailField('Email', unique=True, max_length=100)
    codeword = models.CharField('Кодовое слово', max_length=50, blank=True)
    role = models.CharField('Роль', max_length=20, choices=[
        ('admin', 'Админ'),
        ('employee', 'Сотрудник'),
        ('teacher', 'Преподаватель')
    ])
    phone = models.CharField('Телефон', max_length=20, blank=True)
    registration_date = models.DateTimeField('Дата регистрации', default=timezone.now)
    last_login = models.DateTimeField('Последний вход', blank=True, null=True)
    status = models.CharField('Статус', max_length=20, choices=STATUS_CHOICES, default='pending')
    avatar = models.CharField('Аватар', max_length=255, blank=True)
    is_confirmed = models.BooleanField('Подтвержден', default=False)
    is_active = models.BooleanField('Активен', default=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name', 'role']

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def __str__(self):
        return self.email

    def log_action(self, action, target, details=''):
        """Логирование действия через хранимую процедуру"""
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.callproc('log_user_action', [self.id, action, target, details])

# ✅ Теперь получаем User модель для других моделей
User = get_user_model()

class Discipline(models.Model):
    SEMESTER_CHOICES = [
        ('1', '1-й семестр'),
        ('2', '2-й семестр'),
        ('3', '3-й семестр'),
        ('4', '4-й семестр'),
    ]

    name = models.CharField('Название дисциплины', max_length=200, help_text='Полное название учебной дисциплины')
    short_name = models.CharField('Краткое название', max_length=50, blank=True, help_text='Короткое название для таблиц и списков')
    description = models.TextField('Описание', blank=True, help_text='Краткое описание содержания дисциплины')
    hours = models.PositiveIntegerField('Количество часов', default=0, help_text='Общее количество аудиторных часов')
    semester = models.CharField('Семестр', max_length=20, choices=SEMESTER_CHOICES, default='1', help_text='Академический семестр')
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)
    is_active = models.BooleanField('Активна', default=True, help_text='Доступна для использования в системе')

    class Meta:
        verbose_name = 'Дисциплина'
        verbose_name_plural = 'Дисциплины'
        ordering = ['name']
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['semester']),
            models.Index(fields=['is_active']),
        ]

    def __str__(self):
        return f"{self.get_semester_display()} - {self.name}"

    def get_semester_display(self):
        return dict(self.SEMESTER_CHOICES).get(self.semester, self.semester)

    @classmethod
    def get_active_disciplines(cls):
        return cls.objects.filter(is_active=True)

    @classmethod
    def get_semester_stats(cls):
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM get_semester_stats()")
            return dict(cursor.fetchall())

    def save(self, *args, **kwargs):
        if self.short_name:
            self.short_name = self.short_name.strip()
        super().save(*args, **kwargs)

class StudyGroup(models.Model):
    COURSE_CHOICES = [
        ('1', '1-й курс'),
        ('2', '2-й курс'),
        ('3', '3-й курс'),
        ('4', '4-й курс'),
    ]

    name = models.CharField('Название группы', max_length=20, unique=True)
    course = models.CharField('Курс', max_length=10, choices=COURSE_CHOICES, default='1')
    semester = models.CharField('Семестр', max_length=20, choices=Discipline.SEMESTER_CHOICES, default='1')
    students_count = models.PositiveIntegerField('Количество студентов', default=0)
    is_active = models.BooleanField('Активна', default=True)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)

    class Meta:
        verbose_name = 'Учебная группа'
        verbose_name_plural = 'Учебные группы'
        ordering = ['course', 'name']

    def __str__(self):
        return f"{self.get_course_display()} - {self.name}"

    def get_course_display(self):
        return dict(self.COURSE_CHOICES).get(self.course, self.course)

    def refresh_students_count(self):
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.callproc('update_group_students_count', [self.id])

class Building(models.Model):
    name = models.CharField('Название корпуса', max_length=100, unique=True)
    short_name = models.CharField('Краткое название', max_length=20, blank=True)
    address = models.TextField('Адрес', blank=True)
    floors_count = models.PositiveIntegerField('Количество этажей', default=1)
    description = models.TextField('Описание', blank=True)
    is_active = models.BooleanField('Активен', default=True)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)

    class Meta:
        verbose_name = 'Корпус'
        verbose_name_plural = 'Корпуса'
        ordering = ['name']

    def __str__(self):
        return self.name

    @classmethod
    def get_active_count(cls):
        return cls.objects.filter(is_active=True).count()

class Classroom(models.Model):
    CAPACITY_CHOICES = [
        ('small', 'Маленькая (до 30 мест)'),
        ('medium', 'Средняя (30-60 мест)'),
        ('large', 'Большая (60+ мест)'),
    ]

    number = models.CharField('Номер аудитории', max_length=20)
    building = models.ForeignKey(Building, on_delete=models.CASCADE, verbose_name='Корпус', related_name='classrooms')
    floor = models.PositiveIntegerField('Этаж', default=1)
    capacity = models.PositiveIntegerField('Вместимость', default=30)
    capacity_type = models.CharField('Тип вместимости', max_length=20, choices=CAPACITY_CHOICES, default='medium')
    equipment = models.TextField('Оборудование', blank=True, help_text='Перечислите через запятую: проектор, доска, etc.')
    is_active = models.BooleanField('Активна', default=True)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)

    class Meta:
        verbose_name = 'Аудитория'
        verbose_name_plural = 'Аудитории'
        ordering = ['building__name', 'floor', 'number']
        unique_together = ['building', 'number']

    def __str__(self):
        return f"{self.building.short_name or self.building.name} {self.number} (этаж {self.floor})"

    @classmethod
    def get_active_count(cls):
        return cls.objects.filter(is_active=True).count()

class TeacherAssignment(models.Model):
    teacher = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        verbose_name='Преподаватель',
        limit_choices_to={'role': 'teacher', 'status': 'active', 'is_active': True},
        related_name='teacher_assignments'
    )
    discipline = models.ForeignKey(Discipline, on_delete=models.CASCADE, verbose_name='Дисциплина')
    group = models.ForeignKey(StudyGroup, on_delete=models.CASCADE, verbose_name='Группа')
    hours_per_week = models.PositiveIntegerField('Часов в неделю', default=2)
    semester = models.CharField('Семестр', max_length=20, blank=True, default='1')
    is_active = models.BooleanField('Активно', default=True)
    created_at = models.DateTimeField('Дата назначения', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)

    class Meta:
        verbose_name = 'Назначение преподавателя'
        verbose_name_plural = 'Назначения преподавателей'
        unique_together = ['teacher', 'discipline', 'group']
        ordering = ['-created_at']

    def get_teacher_name(self):
        return self.teacher.full_name if hasattr(self.teacher, 'full_name') else self.teacher.email

    def get_semester_display(self):
        return f"{self.semester}-й семестр" if self.semester else "Не указан"

    def save(self, *args, **kwargs):
        if self.discipline:
            self.hours_per_week = getattr(self.discipline, 'hours', 2) or 2
        if self.group:
            self.semester = self.group.semester or '1'
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.teacher_id:
            self.teacher.log_action('delete_teacher_assignment', f"{self.teacher.id} - {self.discipline.name}")
        super().delete(*args, **kwargs)

    def __str__(self):
        return f"{self.get_teacher_name()} → {self.discipline.name} ({self.group})"

    @classmethod
    def get_teacher_load(cls, teacher_id):
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM get_teacher_load(%s)", [teacher_id])
            return cursor.fetchall()

class UserAction(models.Model):
    ACTION_CHOICES = [
        ('login', 'Вход в систему'),
        ('logout', 'Выход из системы'),
        ('create_user', 'Создание пользователя'),
        ('edit_user', 'Редактирование пользователя'),
        ('delete_user', 'Удаление пользователя'),
        ('create_discipline', 'Создание дисциплины'),
        ('edit_discipline', 'Редактирование дисциплины'),
        ('delete_discipline', 'Удаление дисциплины'),
        ('create_group', 'Создание группы'),
        ('edit_group', 'Редактирование группы'),
        ('delete_group', 'Удаление группы'),
        ('create_building', 'Создание корпуса'),
        ('edit_building', 'Редактирование корпуса'),
        ('delete_building', 'Удаление корпуса'),
        ('create_classroom', 'Создание аудитории'),
        ('edit_classroom', 'Редактирование аудитории'),
        ('delete_classroom', 'Удаление аудитории'),
        ('create_teacher_assignment', 'Назначение преподавателя'),
        ('edit_teacher_assignment', 'Редактирование назначения'),
        ('delete_teacher_assignment', 'Удаление назначения'),
        ('other', 'Другое действие'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='Пользователь', related_name='actions')
    action = models.CharField('Действие', max_length=50, choices=ACTION_CHOICES)
    target = models.CharField('Объект действия', max_length=200, blank=True, help_text='Название сущности')
    details = models.TextField('Детали', blank=True, help_text='Дополнительная информация о действии')
    timestamp = models.DateTimeField('Время действия', default=timezone.now)

    class Meta:
        verbose_name = 'Действие пользователя'
        verbose_name_plural = 'Действия пользователей'
        ordering = ['-timestamp']

    def __str__(self):
        return f"{self.user.email} – {self.get_action_display()} ({self.target})"

class UserSchedule(models.Model):
    DAYS_CHOICES = [
        ('Пн', 'Понедельник'),
        ('Вт', 'Вторник'),
        ('Ср', 'Среда'),
        ('Чт', 'Четверг'),
        ('Пт', 'Пятница'),
        ('Сб', 'Суббота'),
        ('Вс', 'Воскресенье'),
    ]

    SLOTS = [
        ('08:00', '09:30'),
        ('09:45', '11:15'),
        ('11:30', '13:00'),
        ('13:30', '15:00'),
        ('15:15', '16:45'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='schedules')
    day = models.CharField(max_length=2, choices=DAYS_CHOICES)
    start_time = models.CharField(max_length=5, choices=[(slot[0], f"{slot[0]}–{slot[1]}") for slot in SLOTS])
    end_time = models.CharField(max_length=5, choices=[(slot[1], slot[1]) for slot in SLOTS])
    discipline = models.ForeignKey(Discipline, on_delete=models.PROTECT)
    group = models.ForeignKey(StudyGroup, on_delete=models.PROTECT)
    classroom = models.ForeignKey(Classroom, on_delete=models.PROTECT, null=True, blank=True)
    building = models.ForeignKey(Building, on_delete=models.PROTECT, null=True, blank=True)
    teacher_name = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['user', 'day', 'start_time']
        ordering = ['day', 'start_time']

    def __str__(self):
        name = self.teacher_name or self.user.email
        return f"{name} - {self.day} {self.start_time}"

class Request(models.Model):
    REQUEST_TYPE_CHOICES = [
        ('replacement', 'Замена занятия'),
        ('change', 'Изменение занятия'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Ожидает'),
        ('approved', 'Одобрено'),
        ('rejected', 'Отклонено'),
    ]

    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_requests')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_requests')
    request_type = models.CharField('Тип заявки', max_length=20, choices=REQUEST_TYPE_CHOICES)
    description = models.TextField('Описание', blank=True, help_text='Причина замены или изменения занятия')
    status = models.CharField('Статус', max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)

    class Meta:
        verbose_name = 'Заявка'
        verbose_name_plural = 'Заявки'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_request_type_display()} ({self.sender} → {self.recipient})"
