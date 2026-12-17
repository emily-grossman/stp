
import uuid
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin

class RoleType(models.TextChoices):
    ADMIN = 'ADMIN', 'Administrator'
    TRAINER = 'TRAINER', 'Trainer'
    ATHLETE = 'ATHLETE', 'Athlete'

class PermissionEntity(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return f"{self.code} — {self.description}"

    class Meta:
        verbose_name = 'Разрешение'
        verbose_name_plural = 'Разрешения'

class UserRoleEntity(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    type = models.CharField(max_length=10, choices=RoleType.choices)
    permissions = models.ManyToManyField(PermissionEntity, blank=True, related_name='roles')

    def __str__(self):
        return f"{self.get_type_display()}"

    class Meta:
        verbose_name = 'Роль пользователя'
        verbose_name_plural = 'Роли пользователей'



class UserEntityManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('Email is required')
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(email, password, **extra_fields)


class UserEntity(AbstractBaseUser, PermissionsMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    role = models.ForeignKey(UserRoleEntity, on_delete=models.PROTECT, null=True)
    is_active = models.BooleanField(default=True)

    age = models.IntegerField(null=True)

    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(auto_now_add=True, verbose_name="Дата регистрации")
    objects = UserEntityManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    def natural_key(self):
        return (self.email,)

    def get_full_name(self):
        return self.email

    def get_short_name(self):
        return self.email

    class Meta:
        app_label = 'auth_core'
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

class SessionEntity(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(UserEntity, on_delete=models.CASCADE, related_name='sessions')
    token = models.CharField(max_length=255, unique=True)
    expires_at = models.DateTimeField()
    device_info = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"Session {self.id[:8]}... for {self.user.email}"

    class Meta:
        verbose_name = 'Сессия'
        verbose_name_plural = 'Сессии'
        ordering = ['-expires_at']