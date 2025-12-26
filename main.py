from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from contextlib import asynccontextmanager
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
import auth, database
from jose import jwt, JWTError
from starlette import status

from database import engine, Base, get_db
import models, schemas

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield

app = FastAPI(lifespan=lifespan)


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

async def get_current_user(token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Siz dizimnen ótpegensiz",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    result = await db.execute(select(models.User).where(models.User.username == username))
    user = result.scalar_one_or_none()

    if not user:
        raise credentials_exception
    
    return user
	

@app.post("/login")
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(models.User).where(models.User.username == form_data.username))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=400, detail="Login qáte")

    if not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Parol qáte")

    access_token = auth.create_access_token(data={"sub": form_data.username})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/users/me")
async def read_users_me(current_user: models.User = Depends(get_current_user)):
    return {"username": current_user.username, "message": "Siz usı betti kóriw huqıqına iyesiz!"}

@app.post("/posts/", response_model=schemas.PostResponse)
async def create_post(post: schemas.PostCreate, db: AsyncSession = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    new_post = models.Post(**post.dict())
    
    db.add(new_post) 
    await db.commit()
    await db.refresh(new_post)

    return new_post

@app.get("/posts/", response_model=list[schemas.PostResponse])
async def read_posts(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(models.Post))
    posts = result.scalars().all()
    return posts

@app.get("/posts/{post_id}", response_model=schemas.PostResponse)
async def read_post(post_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(models.Post).where(models.Post.id == post_id))
    post = result.scalar_one_or_none()

    if post is None:
        raise HTTPException(status_code=404, detail="Post tabılmadı")
    return post

@app.put("/posts/{post_id}", response_model=schemas.PostResponse)
async def update_post(post_id: int, post_update: schemas.PostCreate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(models.Post).where(models.Post.id == post_id))
    post = result.scalar_one_or_none()

    if post is None:
        raise HTTPException(status_code=404, detail="Post tabılmadı")

    post.title = post_update.title
    post.content = post_update.content
    post.is_published = post_update.is_published

    await db.commit()
    await db.refresh(post)
    return post

@app.delete("/posts/{post_id}")
async def delete_post(post_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(models.Post).where(models.Post.id == post_id))
    post = result.scalar_one_or_none()

    if post is None:
        raise HTTPException(status_code=404, detail="Post tabılmadı")

    await db.delete(post)
    await db.commit()

    return {"message": "Post óshirildi"}