import time  # to fake a slow SMS API
from datetime import datetime  # to get the current time

from app.cache import clear_drivers_list_cache  # wipe the list cache after we change data
from app.celery_app import celery  # our Celery app
from app.database import SessionLocal  # to open our OWN db session
from app.models import Drivers


@celery.task(name="send_welcome_message")  # this function can now run in the background
def send_welcome_message(driver_id: int):  # receive an ID, NOT the driver object

    time.sleep(3)  # pretend the SMS API is slow 🐢
    db = SessionLocal()  # the worker is a separate program → its own session
    try:
        driver = db.get(Drivers, driver_id)  # load the driver by id (fresh from the DB)
        if driver is None:  # deleted meanwhile? stop quietly
            return f"driver {driver_id} not found"
        message = f"Welcome to Mini-DMS, {driver.name}! 🚐"
        print(f"📱 SMS to {driver.phone or 'no phone'}: {message}")  # fake SMS → shows in the worker terminal
        driver.welcome_sent_at = datetime.now()  # mark: SMS sent at this time
        db.commit()  # SAVE → UPDATE Drivers SET  welcome_sent_at = ...
        clear_drivers_list_cache()  # data changed → old cached list is wrong

        return message  # stored in the backend as the result
    finally:
        db.close()  # always close (like get_db)
