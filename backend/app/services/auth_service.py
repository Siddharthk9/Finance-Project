"""Authentication and user profile service."""

from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import PasswordUpdate, TokenResponse, UserLogin, UserOut, UserRegister, UserUpdate
from app.utils.exceptions import BadRequestError, ConflictError, UnauthorizedError
from app.utils.security import create_access_token, hash_password, revoke_token, verify_password


class AuthService:
    def __init__(self, db: Session):
        self.repo = UserRepository(db)

    def register(self, payload: UserRegister) -> TokenResponse:
        email = payload.email.lower().strip()
        if self.repo.get_by_email(email):
            raise ConflictError("An account with this email already exists.")

        user = User(
            full_name=payload.full_name.strip(),
            email=email,
            hashed_password=hash_password(payload.password),
            currency=payload.currency.strip().upper(),
        )
        created = self.repo.create(user)
        token = create_access_token(created.id, created.email)
        return TokenResponse(access_token=token, user=UserOut.model_validate(created))

    def login(self, payload: UserLogin) -> TokenResponse:
        email = payload.email.lower().strip()
        user = self.repo.get_by_email(email)
        if not user or not verify_password(payload.password, user.hashed_password):
            raise UnauthorizedError("Invalid email or password.")
        if not user.is_active:
            raise UnauthorizedError("Account is inactive.")

        token = create_access_token(user.id, user.email)
        return TokenResponse(access_token=token, user=UserOut.model_validate(user))

    def logout(self, token: str | None) -> dict:
        if token:
            revoke_token(token)
        return {"message": "Successfully logged out."}

    def update_profile(self, user: User, payload: UserUpdate) -> UserOut:
        if payload.full_name is not None:
            user.full_name = payload.full_name.strip()
        if payload.currency is not None:
            user.currency = payload.currency.strip().upper()
        if payload.monthly_budget_limit is not None:
            user.monthly_budget_limit = payload.monthly_budget_limit
        if payload.alert_threshold is not None:
            user.alert_threshold = payload.alert_threshold
        if payload.theme_preference is not None:
            user.theme_preference = payload.theme_preference

        updated = self.repo.save(user)
        return UserOut.model_validate(updated)

    def change_password(self, user: User, payload: PasswordUpdate) -> dict:
        if not verify_password(payload.current_password, user.hashed_password):
            raise BadRequestError("Current password is incorrect.")
        user.hashed_password = hash_password(payload.new_password)
        self.repo.save(user)
        return {"message": "Password updated successfully."}
