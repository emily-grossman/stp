from datetime import datetime, timedelta
from typing import Dict, Any
from .interfaces import Authenticatable, Authorizable, SessionManager, UserRepository, PermissionService,SessionRepository
from .models import UserEntity, SessionEntity
from .utils import PasswordHasher, TokenGenerator
from .repositories import UserRepositoryImpl, PermissionServiceImpl, SessionRepositoryImpl
from django.utils import timezone
import os

class AuthenticationService(Authenticatable):
    def __init__(self, user_repo: UserRepositoryImpl):
        self.repo = user_repo
    # Метод 17
    def authenticate(self, credentials: Dict[str, str]) -> Dict[str, Any]:  # Проверяет логин/пароль и возвращает результат аутентификации
        user_inf = self.repo.find_by_email(credentials["email"])

        user = UserEntity.objects.filter(id=user_inf['id']).first()

        if not user or not user.check_password(credentials["password"]):
            raise ValueError("Invalid credentials")

        if not user.is_active:
            raise ValueError("Account is inactive")

        self.check_password_policy(credentials["password"])
        return {"user_id": str(user.id), "status": "authenticated"}

    # Метод 18
    @staticmethod
    def hash_password(plain: str) -> str:  # Хэширует пароль перед сохранением
        return PasswordHasher.hash_password(plain)

    # Метод 19
    @staticmethod
    def check_password_policy(password: str) -> None: #Проверяет сложность пароля
        if len(password) < 6:
            raise ValueError("Password too short")

    # Метод 20
    def create_user_record(self, data: Dict[str, str]) -> Dict[str, Any]:  #  Создаёт запись пользователя с хешированием пароля
        data["hash"] = self.hash_password(data["password"])
        return self.repo.save(data)

    # Метод 21
    def change_password(self, user_id: str, old_password: str, new_password: str) -> Dict[str, Any]:
        # Меняет пароль пользователя с проверкой старого пароля и политики нового

        user = UserEntity.objects.filter(id=user_id).first()
        if not user:
            raise ValueError("User not found")

        if not user.check_password(old_password):
            raise ValueError("Old password is incorrect")


        self.check_password_policy(new_password)

        user.set_password(new_password)
        user.save()

        return {
            "user_id": str(user.id),
            "status": "password_changed",
            "message": "Password successfully changed"
        }

class AuthorizationService(Authorizable):
    def __init__(self, perm_service: PermissionServiceImpl, session_repo: SessionRepositoryImpl = None):
        self.perm_service = perm_service
        self.session_repo = session_repo or SessionRepositoryImpl()
        self.log_file_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),  # auth_project/
            'access_log.txt'
        )

    # Метод 22
    def is_currently_authorized(self, user_id: str) -> bool:
        # Проверяет, авторизован ли пользователь в данный момент (есть ли у него активная неистекшая сессия).

        try:
            user = UserEntity.objects.get(id=user_id)
            if not user.is_active:
                return False
        except UserEntity.DoesNotExist:
            return False

        # 2. Проверяем наличие активной сессии
        return SessionEntity.objects.filter(
            user_id=user_id,
            expires_at__gt=timezone.now()
        ).exists()

    # Метод 23
    def log_access_attempt(self, user_id: str, action: str, success: bool, details: str = "") -> None:
        # Логирует попытку доступа пользователя в текстовый файл.
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        try:
            user = UserEntity.objects.get(id=user_id)
            user_email = user.email
            user_role = user.role.type if user.role else 'NO_ROLE'
        except UserEntity.DoesNotExist:
            user_email = 'UNKNOWN'
            user_role = 'UNKNOWN'
        except Exception as e:
            user_email = f'ERROR: {str(e)}'
            user_role = 'ERROR'

        status = "SUCCESS" if success else "DENIED"

        log_entry = (
            f"[{timestamp}] {status} | "
            f"User: {user_email} | "
            f"Role: {user_role} | "
            f"Action: {action} | "
            f"Details: {details}\n"
        )


        try:
            with open(self.log_file_path, 'a', encoding='utf-8') as log_file:
                log_file.write(log_entry)
        except Exception as e:
            print(f"Ошибка записи в лог: {e}")

    # Метод 24
    def revoke_access(self, user_id: str, reason: str = "") -> bool:

        #  Отзывает доступ пользователя: блокирует аккаунт и завершает все сессии

        try:

            user = UserEntity.objects.get(id=user_id)

            user.is_active = False
            user.save()


            self.session_repo.invalidate_by_user(user_id)


            self.log_access_attempt(
                user_id=user_id,
                action='REVOKE_ACCESS',
                success=True,
                details=f"Account blocked. Reason: {reason}"
            )

            return True

        except UserEntity.DoesNotExist:

            return False
        except Exception as e:

            return False

class SessionService(SessionManager):
    def __init__(self, session_repo: SessionRepository, token_gen: TokenGenerator = TokenGenerator):
        self.repo = session_repo
        self.token_gen = token_gen

    # Метод 25
    def create_session(self, user_id: str, device_info: str) -> Dict[str, Any]: #  Создаёт новую сессию с токеном
        token = self.generate_token(user_id)
        expires_at = timezone.now() + timedelta(hours=24)
        self.repo.save({"user_id": user_id, "token": token, "expires_at": expires_at, "device": device_info})
        return {"token": token, "expires_at": expires_at.isoformat()}

    # Метод 26
    def validate_session(self, token: str) -> bool:
        # Проверяет валидность токена
        session = self.repo.find_by_token(token)

        if not session:
            return False

        return self.check_expiry(session['expires_at'])

    # Метод 27
    def refresh(self, token: str) -> Dict[str, Any]:

        # Продлевает срок действия существующей сессии.

        session = self.repo.find_by_token(token)
        if not session:
            raise ValueError("Session not found")

        if not self.check_expiry(session['expires_at']):
            raise ValueError("Session already expired")

        new_expires_at = session['expires_at'] + timedelta(hours=24)

        self.repo.update_expires(token, new_expires_at)

        return {
            "token": token,
            "expires_at": new_expires_at.isoformat(),
            "user_id": session['user_id']
        }

    # Метод 28
    def generate_token(self, user_id: str) -> str: # Генерирует новый токен
        return self.token_gen.generate(user_id)

    # Метод 29
    def parse_token(self, token: str) -> Dict[str, str]: # Извлекает данные из токена
        return self.token_gen.parse(token)

    # Метод 30
    @staticmethod
    def check_expiry(expires_at) -> bool:
        # Проверяет, не истёк ли срок действия

        if isinstance(expires_at, str):
            expires_at = datetime.fromisoformat(expires_at)

        if timezone.is_naive(expires_at):
            expires_at = timezone.make_aware(expires_at)

        return expires_at > timezone.now()