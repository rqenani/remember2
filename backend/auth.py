from fastapi import APIRouter, Depends, HTTPException, Response, Request
from fastapi.responses import RedirectResponse, JSONResponse
from authlib.integrations.starlette_client import OAuth
from itsdangerous import TimestampSigner, BadSignature
from sqlmodel import Session, select
from .config import settings
from .database import get_session
from .models import User
from datetime import datetime, timedelta
import jwt

router = APIRouter(prefix="/auth", tags=["auth"])

oauth = OAuth()
oauth.register(
    name='google',
    client_id=settings.GOOGLE_CLIENT_ID,
    client_secret=settings.GOOGLE_CLIENT_SECRET,
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={'scope': 'openid email profile'}
)

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

@router.get("/google/login")
async def google_login(request: Request):
    redirect_uri = settings.OAUTH_REDIRECT_URI
    return await oauth.google.authorize_redirect(request, redirect_uri)

@router.get("/google/callback")
async def google_callback(request: Request, session: Session = Depends(get_session)):
    try:
        token = await oauth.google.authorize_access_token(request)
    except Exception as e:
        raise HTTPException(status_code=400, detail="OAuth authorization failed")

    userinfo = token.get('userinfo')
    if userinfo is None:
        # Fallback to userinfo endpoint
        resp = await oauth.google.get('userinfo')
        userinfo = resp.json()

    email = userinfo.get("email")
    name = userinfo.get("name") or email.split("@")[0]
    avatar = userinfo.get("picture")

    if not email:
        raise HTTPException(status_code=400, detail="Email not provided by Google")

    user = session.exec(select(User).where(User.email == email)).first()
    if not user:
        user = User(email=email, name=name, avatar=avatar, plan="free")
        session.add(user)
        session.commit()
        session.refresh(user)

    # Create cookie JWT
    access_token = create_access_token({"sub": str(user.id), "email": user.email, "plan": user.plan})
    response = RedirectResponse(url=f"{settings.FRONTEND_URL}/app")
    # httpOnly cookie
    response.set_cookie("access_token", access_token, httponly=True, samesite="lax")
    return response

@router.post("/logout")
def logout():
    response = JSONResponse({"ok": True})
    response.delete_cookie("access_token")
    return response
