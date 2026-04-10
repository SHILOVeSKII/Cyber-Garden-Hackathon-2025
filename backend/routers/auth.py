"""Auth router -- thin controller, delegates to AuthService."""
from fastapi import APIRouter, Depends, HTTPException, status

from backend.dependencies import get_auth_service
from backend.schemas.auth import UserRegister, UserLogin, Token, TokenRefresh, UserResponse
from backend.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserRegister,
    service: AuthService = Depends(get_auth_service),
):
    return await service.register(user_data)


@router.post("/login", response_model=Token)
async def login(
    user_data: UserLogin,
    service: AuthService = Depends(get_auth_service),
):
    user = await service.authenticate(user_data)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token, refresh_token = await service.create_tokens(user)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }


@router.post("/refresh", response_model=dict)
async def refresh_token(
    token_data: TokenRefresh,
    service: AuthService = Depends(get_auth_service),
):
    access_token = await service.refresh_access_token(token_data.refresh_token)
    return {"access_token": access_token, "token_type": "bearer"}
