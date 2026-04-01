from app.schemas.auth import RefreshTokenRequest, ForgotPasswordRequest, ResetPasswordRequest, ForgotPasswordDataResponse, ResetPasswordDataResponse, RefreshTokenDataResponse, LoginResponse, ForgotPasswordResponse, ResetPasswordResponse, RefreshTokenResponse
from app.core.security import create_access_token
from app.crud.refresh_token import create_refresh_token, get_by_token, delete as delete_refresh_token
from fastapi import HTTPException
from app.crud.user import get_user_by_email, update_user
from fastapi import APIRouter, Depends
from app.schemas.auth import LoginRequest, LoginDataResponse
from app.db.session import get_db
from sqlalchemy.orm import Session
from app.utils.email import send_reset_password_email
import secrets
import datetime
from datetime import timedelta

auth_router = APIRouter()

@auth_router.post("/login", response_model=LoginDataResponse)
def login(data:LoginRequest, db: Session = Depends(get_db)):
    user = get_user_by_email(db, data.email)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not user.compare_password(data.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    refresh_token = create_refresh_token(db, user.id)
    access_token = create_access_token(user.id)
    return LoginDataResponse(message="Login successful", data=LoginResponse(access_token=access_token, refresh_token=refresh_token.token, user=user))

@auth_router.post("/forgot-password", response_model=ForgotPasswordDataResponse)
def forgot_password(data: ForgotPasswordRequest, db: Session = Depends(get_db)):
    user = get_user_by_email(db, data.email)
    if not user:
        # Avoid giving away whether email exists or not
        return ForgotPasswordDataResponse(message="If that email exists, a reset link has been sent")

    token = secrets.token_urlsafe(32)
    user.reset_password_token = token
    user.reset_password_token_expires_at = datetime.datetime.utcnow() + timedelta(hours=1)
    update_user(db, user)

    send_reset_password_email(user.email, token)
    return ForgotPasswordDataResponse(message="If that email exists, a reset link has been sent")

@auth_router.post("/reset-password", response_model=ResetPasswordDataResponse)
def reset_password(data: ResetPasswordRequest, db: Session = Depends(get_db)):
    # Find user with matching token
    from app.models.user import User
    user = db.query(User).filter(User.reset_password_token == data.token).first()
    
    if not user:
        raise HTTPException(status_code=400, detail="Invalid token")
    
    if user.reset_password_token_expires_at and user.reset_password_token_expires_at < datetime.datetime.utcnow():
        raise HTTPException(status_code=400, detail="Token expired")
        
    user.encrypt_password(data.password)
    user.reset_password_token = None
    user.reset_password_token_expires_at = None
    update_user(db, user)
    
    return ResetPasswordDataResponse(message="Password reset successfully")

@auth_router.post("/refresh-token", response_model=RefreshTokenDataResponse)
def refresh_token(data: RefreshTokenRequest, db: Session = Depends(get_db)):
    token_obj = get_by_token(db, data.refresh_token)
    if not token_obj:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
        
    if token_obj.expires_at and token_obj.expires_at < datetime.datetime.utcnow():
        delete_refresh_token(db, token_obj)
        raise HTTPException(status_code=401, detail="Refresh token expired")
        
    # generate new access token
    access_token = create_access_token(token_obj.user_id)
    # optionally, rotate refresh token
    delete_refresh_token(db, token_obj)
    new_refresh_token = create_refresh_token(db, token_obj.user_id)
    
    return RefreshTokenDataResponse(message="Token refreshed successfully", data=RefreshTokenResponse(access_token=access_token, refresh_token=new_refresh_token.token))

@auth_router.post("/revoke-token")
def revoke_token(data: RefreshTokenRequest, db: Session = Depends(get_db)):
    token_obj = get_by_token(db, data.refresh_token)
    if token_obj:
        delete_refresh_token(db, token_obj)
    return {"message": "Token revoked successfully"}
