
from django import forms
from django.contrib.auth import password_validation
from .models import UserEntity, UserRoleEntity, RoleType


class RegisterForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput, label="Пароль")
    password_confirm = forms.CharField(widget=forms.PasswordInput, label="Подтвердите пароль")
    role = forms.ChoiceField(choices=RoleType.choices, label="Роль")
    age = forms.DecimalField(min_value=0, label="Возраст")

    class Meta:
        model = UserEntity
        fields = ['email', 'password', 'password_confirm']

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if UserEntity.objects.filter(email=email).exists():
            raise forms.ValidationError("Пользователь с таким email уже существует")
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        password_confirm = cleaned_data.get("password_confirm")
        age = cleaned_data.get("age")

        if password and password_confirm and password != password_confirm:
            raise forms.ValidationError("Пароли не совпадают")


        # if age is None or age < 18:
        #     raise forms.ValidationError("Возраст меньше 18")


        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        role_type = self.cleaned_data.get('role')
        role_instance, _ = UserRoleEntity.objects.get_or_create(type=role_type)  # Получаем объект
        user.role = role_instance  # Присваиваем объект, а не строку
        user.age = None
        user.set_password(self.cleaned_data["password"])

        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={'placeholder': 'email@example.com'}))
    password = forms.CharField(widget=forms.PasswordInput)

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get("email")
        password = cleaned_data.get("password")

        if email and password:
            from django.contrib.auth import authenticate
            user = authenticate(email=email, password=password)
            if not user or not user.is_active:
                raise forms.ValidationError("Неверный email или пароль, либо аккаунт не активен")
            cleaned_data['user'] = user
        return cleaned_data


class ProfileForm(forms.ModelForm):
    class Meta:
        model = UserEntity
        fields = ['email', 'is_active']  # Можно добавить другие поля профиля
        widgets = {
            'email': forms.EmailInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Делаем email недоступным для редактирования
        self.fields['email'].disabled = True
        self.fields['is_active'].disabled = True