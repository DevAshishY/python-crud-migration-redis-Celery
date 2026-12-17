from app import tasks
from app.models import Drivers


def test_send_welcome_message_sets_welcome_sent_at(db_session, fake_redis, monkeypatch):
    driver = Drivers(name="Sam", phone="07700900000")
    db_session.add(driver)
    db_session.commit()

    monkeypatch.setattr(tasks.time, "sleep", lambda seconds: None)  # skip the 3 s wait
    monkeypatch.setattr(tasks, "SessionLocal", lambda: db_session)  # task uses the TEST db
    monkeypatch.setattr(db_session, "close", lambda: None)  # keep it open for our checks

    result = tasks.send_welcome_message(driver.id)

    assert result == "Welcome to Mini-DMS, Sam! 🚐"
    db_session.refresh(driver)
    assert driver.welcome_sent_at is not None  # the task wrote the time ✅


def test_send_welcome_message_driver_missing(db_session, fake_redis, monkeypatch):
    monkeypatch.setattr(tasks.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(tasks, "SessionLocal", lambda: db_session)
    monkeypatch.setattr(db_session, "close", lambda: None)

    assert tasks.send_welcome_message(999) == "driver 999 not found"
