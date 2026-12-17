import json  # Redis stores strings → json.dumps / json.loads

from fastapi import APIRouter, Depends, HTTPException, Query  # router, dependency injection, query-param rules
from sqlalchemy.orm import Session  # type hint for the db session

from app.cache import CACHE_TTL, LIST_KEY_PREFIX, clear_drivers_list_cache, redis_client
from app.database import get_db  # gives one session per request
from app.models import Drivers  # the table
from app.schemas import DriverCreate, DriverResponse, DriverUpdate  # form in, receipt out
from app.tasks import send_welcome_message

router = APIRouter(prefix="/drivers", tags=["Drivers"])  # all routes here start with /drivers; group name in /docs

# common function for get_driver_or_404


def get_driver_or_404(driver_id: int, db: Session) -> Drivers:  # a normal function, NOT a route (no @router)
    driver = (
        db.query(Drivers)
        .filter(Drivers.id == driver_id, Drivers.is_deleted.is_(False))  # find it, hide soft-deleted
        .first()
    )
    if driver is None:
        raise HTTPException(
            status_code=404, detail="Driver not found"
        )  # raising inside a helper still stops the route 🛑
    return driver


@router.post(
    "", response_model=DriverResponse, status_code=201
)  # POST /drivers → reply shaped by DriverResponse, code 201
def create_driver(body: DriverCreate, db: Session = Depends(get_db)):  # body checked by DriverCreate; db from get_db
    driver = Drivers(**body.model_dump())  # turn the form into a Drivers row (** = spread, like {...obj})
    db.add(driver)  # put it in the basket (not saved yet)
    db.commit()  # SAVE to the database ✅
    clear_drivers_list_cache()  # data changed → old list is wrong → wipe

    db.refresh(driver)  # reload from DB to get the new id + created_at
    send_welcome_message.delay(driver.id)  # 🎫 queue it → returns instantly, runs in the worker
    return driver  # FastAPI turns it into DriverResponse JSON


@router.get("", response_model=list[DriverResponse])  # GET /drivers → a LIST of drivers
def list_drivers(
    page: int = Query(1, ge=1),  # ?page=1 (default 1, must be ≥ 1)
    limit: int = Query(10, ge=1, le=100),  # ?limit=10 (default 10, between 1 and 100)
    db: Session = Depends(get_db),  # session
):
    # REDIS

    key = f"{LIST_KEY_PREFIX}:page={page}:limit={limit}"  # unique key per page, e.g. ...:page=1:limit=10
    cached = redis_client.get(key)  # look at the board
    if cached:  # ✅ HIT
        return json.loads(cached)  # string → list, send it (MySQL not touched!)

    offset = (page - 1) * limit  # page 1 → skip 0, page 2 → skip 10 (Day 17 formula)
    drivers = (
        db.query(Drivers)  # SELECT * FROM Drivers
        .filter(Drivers.is_deleted.is_(False))  # WHERE is_deleted = false (hide soft-deleted)
        .order_by(Drivers.id)  # ORDER BY id
        .offset(offset)  # OFFSET ...
        .limit(limit)  # LIMIT ...
        .all()  # run it → list (empty [] if none)
    )
    data = [DriverResponse.model_validate(d).model_dump(mode="json") for d in drivers]  # rows → plain dicts
    redis_client.set(key, json.dumps(data), ex=CACHE_TTL)  # write on the board for 5 min
    return data


@router.get("/{driver_id}", response_model=DriverResponse)  # GET /drivers/5 → {driver_id} = 5
def get_driver(driver_id: int, db: Session = Depends(get_db)):  # driver_id comes from the URL, auto-converted to int
    return get_driver_or_404(driver_id, db)


@router.put("/{driver_id}", response_model=DriverResponse)  # PUT /drivers/5
def update_driver(driver_id: int, body: DriverUpdate, db: Session = Depends(get_db)):  # id from URL, changes from body
    driver = get_driver_or_404(driver_id, db)

    changes = body.model_dump(
        exclude_unset=True, exclude_none=True
    )  # only what the user SENT, e.g. {"van_reg": "XY99 ZZZ"}
    for field, value in changes.items():  # loop over each changed field
        setattr(driver, field, value)  # driver.van_reg = "XY99 ZZZ"

    db.commit()  # SAVE the changes (UPDATE ... SET ...)
    clear_drivers_list_cache()  # data changed → old list is wrong → wipe
    db.refresh(driver)  # reload to get the new updated_at
    return driver  # 200 with the updated driver


@router.delete("/{driver_id}", status_code=204)  # DELETE /drivers/5 → 204 No Content
def delete_driver(driver_id: int, db: Session = Depends(get_db)):
    driver = get_driver_or_404(driver_id, db)
    driver.is_deleted = True  # put the "LEFT" sticker on (soft delete)
    db.commit()  # SAVE → UPDATE Drivers SET is_deleted = 1 ...
    clear_drivers_list_cache()  # data changed → old list is wrong → wipe

    # no return → empty body, 204


@router.post("/{driver_id}/restore", response_model=DriverResponse)  # POST /drivers/5/restore → undo a soft delete
def restore_driver(driver_id: int, db: Session = Depends(get_db)):
    driver = (
        db.query(Drivers)
        .filter(
            Drivers.id == driver_id, Drivers.is_deleted.is_(True)
        )  # look ONLY for deleted drivers (opposite of the helper!)
        .first()
    )
    if driver is None:  # not deleted, or doesn't exist
        raise HTTPException(status_code=404, detail="Deleted driver not found")

    driver.is_deleted = False  # peel the "LEFT" sticker off ♻️
    db.commit()  # save
    clear_drivers_list_cache()  # data changed → old list is wrong → wipe

    db.refresh(driver)  # reload
    return driver  # 200, the driver is back
