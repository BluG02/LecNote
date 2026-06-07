from fastapi import FastAPI

from app.database import Base, engine
from app.routers import auth, lectures, pages

Base.metadata.create_all(bind=engine)

app = FastAPI(title="LecNote")
app.include_router(auth.router)
app.include_router(lectures.router)
app.include_router(pages.router)
