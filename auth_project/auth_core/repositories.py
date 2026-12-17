from typing import Dict, Any, List
from django.utils import timezone
from .models import UserEntity, SessionEntity, UserRoleEntity, PermissionEntity, RoleType
from .interfaces import UserRepository, SessionRepository, PermissionService

class UserRepositoryImpl(UserRepository):
    # Метод 1
    def find_by_id(self, user_id: str) -> Dict[str, Any]: # Ищет пользователя по UUID в базе данных.
        user = UserEntity.objects.filter(id=user_id, is_active=True).first()
        return {"id": str(user.id), "email": user.email, "role": user.role.type} if user else {}

    # Метод 2
    def save(self, user_data: Dict[str, Any]) -> Dict[str, Any]: # Создаёт или обновляет пользователя в БД
        role, _ = UserRoleEntity.objects.get_or_create(type=user_data.get("role", RoleType.ATHLETE))


        user = UserEntity.objects.create(
            email=user_data["email"],
            role=role,
            password=""
        )

        if "password" in user_data:
            user.set_password(user_data["password"])
            user.save()

        return {"id": str(user.id), "email": user.email}

    # Метод 3
    @staticmethod
    def find_by_email(email: str) -> Dict[str, Any]:  #  Ищет пользователя по email (для аутентификации)
        user = UserEntity.objects.filter(email=email).first()
        return {"id": str(user.id), "role": user.role} if user else {}

    # Метод 4
    @staticmethod
    def find_active_by_role(role_type: str) -> List[Dict]:  #  Возвращает всех активных пользователей с определённой ролью
        qs = UserEntity.objects.filter(is_active=True, role__type=role_type)
        return [{"id": str(u.id), "email": u.email} for u in qs]

    # Метод 5
    @staticmethod
    def update_status(user_id: str, status: bool) -> None:  #  Активирует или блокирует пользователя
        UserEntity.objects.filter(id=user_id).update(is_active=status)

class SessionRepositoryImpl(SessionRepository):
    # Метод 6
    def save(self, session_data: Dict[str, Any]) -> None:  #  Сохраняет сессию (токен) в базу данных.
        SessionEntity.objects.create(
            user_id=session_data["user_id"], token=session_data["token"],
            expires_at=session_data["expires_at"], device_info=session_data.get("device", "")
        )

    # Метод 7
    def find_by_token(self, token: str) -> Dict[str, Any]:  # Проверяет валидность токена и возвращает информацию о сессии
        sess = SessionEntity.objects.filter(token=token).first()
        return {"user_id": str(sess.user_id), "expires_at": sess.expires_at} if sess else {}

    # Метод 8
    def delete_expired(self) -> int:  # Удаляет все истёкшие сессии из БД
        return SessionEntity.objects.filter(expires_at__lt=timezone.now()).delete()[0]

    # Метод 9

    def count_active_sessions(self, user_id: str) -> int: # Возвращает количество активных (не истёкших) сессий пользователя

        return SessionEntity.objects.filter(
            user_id=user_id,
            expires_at__gt=timezone.now()
        ).count()


    # Метод 10
    @staticmethod
    def find_by_user(user_id: str) -> List[Dict]:  # Возвращает все активные сессии пользователя
        return [{"token": s.token, "device": s.device_info} for s in SessionEntity.objects.filter(user_id=user_id)]

    # Метод 11
    @staticmethod
    def invalidate_by_user(user_id: str) -> int:  # Завершает все сессии пользователя (при выходе или смене пароля)
        return SessionEntity.objects.filter(user_id=user_id).delete()[0]

    # Метод 12
    def update_expires(self, token: str, new_expires_at) -> None:
        # Обновляет срок действия сессии по токену
        SessionEntity.objects.filter(token=token).update(expires_at=new_expires_at)


class PermissionServiceImpl(PermissionService):


    # Метод 13
    def has_role_permission(self, user_id: str, perm_code: str) -> bool: # проверяет, есть ли у пользователя определенные разрешения

        user = UserEntity.objects.get(id=user_id)
        role_id = user.role_id

        return PermissionEntity.objects.filter(
            code=perm_code,
            roles__id=role_id
        ).exists()

    # Метод 14
    def get_user_permissions(self, user_id: str) -> List[str]:  # Возвращает список кодов всех разрешений пользователя
        user = UserEntity.objects.get(id=user_id)
        role_id = user.role_id
        return [p.code for p in PermissionEntity.objects.filter(roles__id=role_id)]

    # Метод 15
    def get_roles_with_permission(self, perm_code: str) -> List[str]: # Возвращает типы ролей, имеющих указанное разрешение
        return list(
            UserRoleEntity.objects.filter(
                permissions__code=perm_code
            ).values_list('type', flat=True)
        )

    # Метод 16
    def get_available_actions(self, user_id: str) -> List[str]: # Возвращает список всех разрешений пользователя
        user = UserEntity.objects.get(id=user_id)
        role_id = user.role_id
        return [p.description for p in PermissionEntity.objects.filter(roles__id=role_id)]
