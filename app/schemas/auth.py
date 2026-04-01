from app.schemas.base import ResponseBase
from app.schemas.user import UserResponse
from pydantic import BaseModel

class LoginRequest(BaseModel):
    email: str
    password: str

class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    user: UserResponse

class ForgotPasswordRequest(BaseModel):
    email: str

class ForgotPasswordResponse(BaseModel):
    pass

class ResetPasswordRequest(BaseModel):
    token: str
    password: str

class ResetPasswordResponse(BaseModel):
    pass

class RefreshTokenRequest(BaseModel):
    refresh_token: str

class RefreshTokenResponse(BaseModel):
    access_token: str
    refresh_token: str

LoginDataResponse = ResponseBase[LoginResponse]
ForgotPasswordDataResponse = ResponseBase[ForgotPasswordResponse]
ResetPasswordDataResponse = ResponseBase[ResetPasswordResponse]
RefreshTokenDataResponse = ResponseBase[RefreshTokenResponse]