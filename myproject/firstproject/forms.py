from django import forms
from django.contrib.auth.forms import AuthenticationForm
from .models import User
from .models import Discipline, StudyGroup
from .models import Building, Classroom, TeacherAssignment
from django import forms
from .models import Request, User, UserSchedule


class RequestForm(forms.ModelForm):
    recipient = forms.ModelChoiceField(
        queryset=User.objects.none(),
        label='Получатель заявки',
        help_text='Выберите сотрудника или преподавателя'
    )

    class Meta:
        model = Request
        fields = ['request_type', 'description', 'recipient']

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user:
            # Если отправитель — сотрудник, то получатель — преподаватель
            if user.role == 'employee':
                self.fields['recipient'].queryset = User.objects.filter(
                    role='teacher',
                    is_active=True,
                    status='active'
                )
            # Если отправитель — преподаватель, то получатель — сотрудник
            elif user.role == 'teacher':
                self.fields['recipient'].queryset = User.objects.filter(
                    role='employee',
                    is_active=True,
                    status='active'
                )


class DisciplineForm(forms.ModelForm):
    # Явно задаем choices для семестра
    SEMESTER_CHOICES = [
        ('1', '1-й семестр'),
        ('2', '2-й семестр'),
        ('3', '3-й семестр'),
        ('4', '4-й семестр'),
    ]

    semester = forms.ChoiceField(
        choices=SEMESTER_CHOICES,
        label='Семестр',
        widget=forms.Select(attrs={
            'class': 'form-select',
            'style': 'width: 100%; padding: 1rem 1.25rem; border: 2px solid var(--border-color); border-radius: var(--radius-md); font-size: 1rem; background: rgba(255, 255, 255, 0.8); backdrop-filter: blur(10px); transition: all 0.3s ease; font-family: inherit; color: var(--text-primary);'
        }),
        required=True
    )

    class Meta:
        model = Discipline
        fields = ['name', 'short_name', 'description', 'hours', 'semester', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Например: Высшая математика',
                'style': 'width: 100%; padding: 1rem 1.25rem; border: 2px solid var(--border-color); border-radius: var(--radius-md); font-size: 1rem; background: rgba(255, 255, 255, 0.8); backdrop-filter: blur(10px); transition: all 0.3s ease; font-family: inherit; color: var(--text-primary);'
            }),
            'short_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Например: Математика',
                'style': 'width: 100%; padding: 1rem 1.25rem; border: 2px solid var(--border-color); border-radius: var(--radius-md); font-size: 1rem; background: rgba(255, 255, 255, 0.8); backdrop-filter: blur(10px); transition: all 0.3s ease; font-family: inherit; color: var(--text-primary);'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Краткое описание дисциплины (необязательно)',
                'style': 'width: 100%; padding: 1rem 1.25rem; border: 2px solid var(--border-color); border-radius: var(--radius-md); font-size: 1rem; background: rgba(255, 255, 255, 0.8); backdrop-filter: blur(10px); transition: all 0.3s ease; font-family: inherit; color: var(--text-primary); resize: vertical;'
            }),
            'hours': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 0,
                'max': 1000,
                'placeholder': '72',
                'style': 'width: 100%; padding: 1rem 1.25rem; border: 2px solid var(--border-color); border-radius: var(--radius-md); font-size: 1rem; background: rgba(255, 255, 255, 0.8); backdrop-filter: blur(10px); transition: all 0.3s ease; font-family: inherit; color: var(--text-primary);'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
                'style': 'width: 1.25rem; height: 1.25rem; margin-top: 0.125rem;'
            }),
        }
        labels = {
            'name': 'Полное название дисциплины *',
            'short_name': 'Краткое название',
            'description': 'Описание',
            'hours': 'Общее количество часов',
            'semester': 'Семестр *',
            'is_active': 'Дисциплина активна',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Делаем обязательными только name и semester
        self.fields['name'].required = True
        self.fields['semester'].required = True
        self.fields['short_name'].required = False
        self.fields['description'].required = False
        self.fields['hours'].required = False
        self.fields['is_active'].required = False

    def clean(self):
        cleaned_data = super().clean()
        name = cleaned_data.get('name', '').strip()
        if not name:
            raise forms.ValidationError('Название дисциплины обязательно для заполнения')
        return cleaned_data
    
# Добавьте в forms.py

class StudyGroupForm(forms.ModelForm):
    COURSE_CHOICES = [
        ('1', '1-й курс'),
        ('2', '2-й курс'),
        ('3', '3-й курс'),
        ('4', '4-й курс'),
    ]
    
    SEMESTER_CHOICES = Discipline.SEMESTER_CHOICES

    class Meta:
        model = StudyGroup
        fields = ['name', 'course', 'semester', 'students_count', 'is_active']  # Убрали curator
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Например: ИТ-21',
                'style': 'width: 100%; padding: 1rem 1.25rem; border: 2px solid var(--border-color); border-radius: var(--radius-md); font-size: 1rem; background: rgba(255, 255, 255, 0.8);'
            }),
            'course': forms.Select(attrs={
                'class': 'form-control',
                'style': 'width: 100%; padding: 1rem 1.25rem; border: 2px solid var(--border-color); border-radius: var(--radius-md); font-size: 1rem; background: rgba(255, 255, 255, 0.8);'
            }),
            'semester': forms.Select(attrs={
                'class': 'form-control',
                'style': 'width: 100%; padding: 1rem 1.25rem; border: 2px solid var(--border-color); border-radius: var(--radius-md); font-size: 1rem; background: rgba(255, 255, 255, 0.8);'
            }),
            'students_count': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 0,
                'max': 100,
                'placeholder': '30',
                'style': 'width: 100%; padding: 1rem 1.25rem; border: 2px solid var(--border-color); border-radius: var(--radius-md); font-size: 1rem; background: rgba(255, 255, 255, 0.8);'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
                'style': 'width: 1.25rem; height: 1.25rem;'
            }),
        }
        labels = {
            'name': 'Название группы *',
            'course': 'Курс *',
            'semester': 'Текущий семестр',
            'students_count': 'Количество студентов',
            'is_active': 'Группа активна',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['name'].required = True
        self.fields['course'].required = True



class RegisterForm(forms.Form):
    first_name = forms.CharField(
        label='Имя',
        max_length=50,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    last_name = forms.CharField(
        label='Фамилия',
        max_length=50,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    patronymic = forms.CharField(
        label='Отчество',
        max_length=50,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    email = forms.EmailField(
        label='Email (логин)',
        max_length=100,
        widget=forms.EmailInput(attrs={'class': 'form-control'})
    )
    codeword = forms.CharField(  # Новое поле
        label='Кодовое слово',
        max_length=50,
        help_text='Секретное слово для восстановления пароля',
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    role = forms.ChoiceField(
        label='Роль',
        choices=[
            ('employee', 'Сотрудник'),
            ('teacher', 'Преподаватель')
        ],
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    phone = forms.CharField(
        label='Телефон',
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    password = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        min_length=8
    )
    password_confirm = forms.CharField(
        label='Повторите пароль',
        widget=forms.PasswordInput(attrs={'class': 'form-control'})
    )

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        password_confirm = cleaned_data.get('password_confirm')
        if password != password_confirm:
            raise forms.ValidationError('Пароли не совпадают')
        return cleaned_data

    def save(self):
        user = User(
            first_name=self.cleaned_data['first_name'],
            last_name=self.cleaned_data['last_name'],
            patronymic=self.cleaned_data['patronymic'],
            email=self.cleaned_data['email'],
            codeword=self.cleaned_data['codeword'],  # Сохраняем кодовое слово
            role=self.cleaned_data['role'],
            phone=self.cleaned_data['phone'],
            status='pending',
            is_confirmed=False
        )
        user.set_password(self.cleaned_data['password'])
        user.save()
        return user



class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Email (логин)'
        self.fields['username'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Ваш email'})
        self.fields['password'].label = 'Пароль'
        self.fields['password'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Ваш пароль'})

class BuildingForm(forms.ModelForm):
    class Meta:
        model = Building
        fields = ['name', 'short_name', 'address', 'floors_count', 'description', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Например: Главный корпус',
                'style': 'width: 100%; padding: 1rem 1.25rem; border: 2px solid var(--border-color); border-radius: var(--radius-md); font-size: 1rem; background: rgba(255, 255, 255, 0.8);'
            }),
            'short_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'ГК',
                'style': 'width: 100%; padding: 1rem 1.25rem; border: 2px solid var(--border-color); border-radius: var(--radius-md); font-size: 1rem; background: rgba(255, 255, 255, 0.8);'
            }),
            'address': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'ул. Университетская, 1',
                'style': 'width: 100%; padding: 1rem 1.25rem; border: 2px solid var(--border-color); border-radius: var(--radius-md); font-size: 1rem; background: rgba(255, 255, 255, 0.8);'
            }),
            'floors_count': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1,
                'max': 50,
                'placeholder': '5',
                'style': 'width: 100%; padding: 1rem 1.25rem; border: 2px solid var(--border-color); border-radius: var(--radius-md); font-size: 1rem; background: rgba(255, 255, 255, 0.8);'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Описание корпуса...',
                'style': 'width: 100%; padding: 1rem 1.25rem; border: 2px solid var(--border-color); border-radius: var(--radius-md); font-size: 1rem; background: rgba(255, 255, 255, 0.8);'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
                'style': 'width: 1.25rem; height: 1.25rem;'
            }),
        }
        labels = {
            'name': 'Название корпуса *',
            'short_name': 'Краткое название',
            'address': 'Адрес',
            'floors_count': 'Количество этажей',
            'description': 'Описание',
            'is_active': 'Корпус активен',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['name'].required = True

class ClassroomForm(forms.ModelForm):
    class Meta:
        model = Classroom
        fields = ['number', 'floor', 'capacity', 'capacity_type', 'equipment', 'is_active']
        widgets = {
            'number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '101',
                'style': 'width: 100%; padding: 1rem 1.25rem; border: 2px solid var(--border-color); border-radius: var(--radius-md); font-size: 1rem; background: rgba(255, 255, 255, 0.8);'
            }),
            'floor': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1,
                'max': 50,
                'style': 'width: 100%; padding: 1rem 1.25rem; border: 2px solid var(--border-color); border-radius: var(--radius-md); font-size: 1rem; background: rgba(255, 255, 255, 0.8);'
            }),
            'capacity': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1,
                'max': 500,
                'placeholder': '30',
                'style': 'width: 100%; padding: 1rem 1.25rem; border: 2px solid var(--border-color); border-radius: var(--radius-md); font-size: 1rem; background: rgba(255, 255, 255, 0.8);'
            }),
            'capacity_type': forms.Select(attrs={
                'class': 'form-control',
                'style': 'width: 100%; padding: 1rem 1.25rem; border: 2px solid var(--border-color); border-radius: var(--radius-md); font-size: 1rem; background: rgba(255, 255, 255, 0.8);'
            }),
            'equipment': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'проектор, интерактивная доска, компьютеры',
                'style': 'width: 100%; padding: 1rem 1.25rem; border: 2px solid var(--border-color); border-radius: var(--radius-md); font-size: 1rem; background: rgba(255, 255, 255, 0.8);'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
                'style': 'width: 1.25rem; height: 1.25rem;'
            }),
        }
        labels = {
            'number': 'Номер аудитории *',
            'floor': 'Этаж *',
            'capacity': 'Вместимость',
            'capacity_type': 'Тип вместимости',
            'equipment': 'Оборудование',
            'is_active': 'Аудитория активна',
        }

    def __init__(self, *args, **kwargs):
        self.building = kwargs.pop('building', None)
        super().__init__(*args, **kwargs)
        self.fields['number'].required = True
        self.fields['floor'].required = True

from django import forms
from django.core.exceptions import ValidationError
from django.db.models import Q
from .models import TeacherAssignment, User, Discipline, StudyGroup

class TeacherAssignmentForm(forms.ModelForm):
    class Meta:
        model = TeacherAssignment
        fields = ['teacher', 'discipline', 'group', 'is_active']  # ✅ ТОЛЬКО ЭТИ ПОЛЯ
        widgets = {
            'teacher': forms.Select(attrs={'class': 'form-select'}),
            'group': forms.Select(attrs={'class': 'form-select'}),
            'discipline': forms.Select(attrs={'class': 'form-select'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'teacher': 'Преподаватель *',
            'discipline': 'Дисциплина *',
            'group': 'Группа *',
            'is_active': 'Назначение активно',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # ✅ ФИЛЬТРЫ только активных
        self.fields['teacher'].queryset = User.objects.filter(
            role='teacher', status='active', is_active=True
        ).order_by('last_name', 'first_name')
        
        self.fields['discipline'].queryset = Discipline.objects.filter(is_active=True).order_by('name')
        self.fields['group'].queryset = StudyGroup.objects.filter(is_active=True).order_by('course', 'name')
        
        # ✅ УДАЛЕНО: self.fields['hours_per_week'].widget = ... (вызывает KeyError!)

    def clean(self):
        cleaned_data = super().clean()
        teacher = cleaned_data.get('teacher')
        discipline = cleaned_data.get('discipline')
        group = cleaned_data.get('group')
        
        if teacher and discipline and group:
            if TeacherAssignment.objects.filter(
                teacher=teacher, discipline=discipline, group=group
            ).exclude(pk=self.instance.pk if self.instance.pk else None).exists():
                raise forms.ValidationError('Такое назначение уже существует')

        return cleaned_data
