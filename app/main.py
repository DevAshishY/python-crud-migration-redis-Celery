from fastapi import FastAPI

# from app import models                                # load models so Base knows the Drivers table
# from app.database import Base, engine                 # parent class + DB connection
from app.routers import drivers  # NEW: load the drivers router

# Base.metadata.create_all(bind=engine)                 # create all tables that don't exist yet  / so we need migration

app = FastAPI(title="MINI DMS")
app.include_router(drivers.router)  # NEW: plug the routes into the app (= app.use("/drivers", router))


@app.get("/")
def health():
    return {"status": "ok", "app": "mini dms"}
