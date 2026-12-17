
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from .models import UserEntity
from .services import SessionService, AuthenticationService
from .repositories import SessionRepositoryImpl, UserRepositoryImpl
from .forms import RegisterForm, LoginForm, ProfileForm
from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.urls import reverse
from django.core.mail import send_mail
from django.conf import settings
from django.utils.http import urlsafe_base64_decode

# Метод 31
def register_view(request):
    # Регистрация нового пользователя
    if request.user.is_authenticated:
        return redirect('web_auth:profile')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)  # Автоматический вход после регистрации
            messages.success(request, f'Аккаунт {user.email} успешно создан!')
            return redirect('web_auth:profile')
    else:
        form = RegisterForm()

    return render(request, 'register.html', {'form': form})


session_svc = SessionService(SessionRepositoryImpl())

# Метод 32
def login_view(request):
    # Вход пользователя с созданием сессии SessionEntity
    if request.user.is_authenticated:
        return redirect('web_auth:profile')

    error = None
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            user = form.cleaned_data['user']


            login(request, user)


            device_info = request.META.get('HTTP_USER_AGENT', 'Unknown Browser')
            session_data = session_svc.create_session(str(user.id), device_info)


            response = redirect('web_auth:profile')
            response.set_cookie(
                'custom_auth_token',
                session_data['token'],
                max_age=86400,
                httponly=True,  # Защита от XSS
                samesite='Lax',  # Защита от CSRF
                secure=request.is_secure()
            )

            messages.success(request, f'Добро пожаловать, {user.email}!')
            return response
        else:
            error = form.errors.get('__all__') or "Ошибка входа"
    else:
        form = LoginForm()

    return render(request, 'login.html', {'form': form, 'error': error})

# Метод 33
@login_required
def profile_view(request):
    # Личный профиль пользователя
    user = request.user
    user_role = user.role.type if hasattr(user, 'role') and user.role else 'Не указана'

    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Профиль обновлён!')
            return redirect('web_auth:profile')
    else:
        form = ProfileForm(instance=user)

    return render(request, 'profile.html', {
        'form': form,
        'user_role': user_role,
        'site_name': 'Auth Service'
    })

# Метод 34
def logout_view(request):
    #Выход из системы
    logout(request)
    messages.info(request, 'Вы успешно вышли из системы')
    return redirect('web_auth:login')


# Метод 35
@login_required
def change_password_view(request):
    # Смена пароля пользователем с проверкой старого пароля
    if request.method == 'POST':
        old_password = request.POST.get('old_password')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')


        if new_password != confirm_password:
            messages.error(request, 'Новые пароли не совпадают')
            return redirect('web_auth:change_password')

        user = request.user


        if not user.check_password(old_password):
            messages.error(request, 'Неверный текущий пароль')
            return redirect('web_auth:change_password')


        try:
            auth_svc = AuthenticationService(UserRepositoryImpl())
            auth_svc.check_password_policy(new_password)

        except ValueError as e:
            messages.error(request, str(e))
            return redirect('web_auth:change_password')


        user.set_password(new_password)
        user.save()


        session_repo = SessionRepositoryImpl()
        session_repo.invalidate_by_user(str(user.id))


        logout(request)

        messages.success(request, 'Пароль успешно изменён! Войдите с новым паролем.')
        return redirect('web_auth:login')

    return render(request, 'change_password.html')


# Метод 36
def password_reset_view(request):
    # Запрос сброса пароля: пользователь вводит email
    if request.user.is_authenticated:
        return redirect('web_auth:profile')

    if request.method == 'POST':
        form = PasswordResetForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            try:
                user = UserEntity.objects.get(email=email, is_active=True)


                token = default_token_generator.make_token(user)
                uid = urlsafe_base64_encode(force_bytes(user.pk))

                # Генерация ссылки для сброса
                reset_url = request.build_absolute_uri(
                    reverse('web_auth:password_reset_confirm', kwargs={'uidb64': uid, 'token': token})
                )


                subject = 'Восстановление пароля'
                message = (
                    f'Здравствуйте, {user.email}!\n\n'
                    f'Для сброса пароля перейдите по ссылке:\n{reset_url}\n\n'
                    f'Если вы не запрашивали сброс пароля, проигнорируйте это письмо.'
                )

                try:
                    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email])
                    print("Email отправлен успешно!")
                except Exception as e:
                    print(f"Ошибка отправки email: {e}")

                    print(f"Ссылка для сброса пароля:\n{reset_url}\n")

                return redirect('web_auth:password_reset_done')

            except UserEntity.DoesNotExist:
                print(f"Пользователь с email {email} не найден или не активен")

            return redirect('web_auth:password_reset_done')
    else:
        form = PasswordResetForm()

    return render(request, 'password_reset.html', {'form': form})



# Метод 37
def password_reset_confirm_view(request, uidb64, token):
    # Подтверждение сброса: пользователь устанавливает новый пароль
    try:
        uid = urlsafe_base64_decode(uidb64).decode()
        user = UserEntity.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, UserEntity.DoesNotExist):
        user = None


    if user is not None and default_token_generator.check_token(user, token):
        if request.method == 'POST':
            new_password = request.POST.get('new_password')
            confirm_password = request.POST.get('confirm_password')


            if new_password != confirm_password:
                messages.error(request, 'Пароли не совпадают')
                return render(request, 'password_reset_confirm.html', {
                    'validlink': True, 'uidb64': uidb64, 'token': token
                })


            try:
                auth_svc = AuthenticationService(UserRepositoryImpl())
                auth_svc.check_password_policy(new_password)

            except ValueError as e:
                messages.error(request, str(e))
                return render(request, 'password_reset_confirm.html', {
                    'validlink': True, 'uidb64': uidb64, 'token': token
                })


            user.set_password(new_password)
            user.save()


            session_repo = SessionRepositoryImpl()
            session_repo.invalidate_by_user(str(user.id))

            return redirect('web_auth:password_reset_complete')


        return render(request, 'password_reset_confirm.html', {
            'validlink': True, 'uidb64': uidb64, 'token': token
        })
    else:

        return render(request, 'password_reset_confirm.html', {'validlink': False})

# Метод 38
def password_reset_done_view(request):
    # Страница-подтверждение 'письмо отправлено'
    return render(request, 'password_reset_done.html')

# Метод 39
def password_reset_complete_view(request):
    # Страница успешного завершения
    return render(request, 'password_reset_complete.html')



