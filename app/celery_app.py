from celery import Celery  # the background-job library

celery = Celery(  # one Celery app for the project (= new Queue)
    "mini_dms",  # app name (shows in logs)
    broker="redis://localhost:6379/1",  # where tickets 🎫 wait: Redis db 1
    backend="redis://localhost:6379/2",  # where results are stored: Redis db 2
    include=["app.tasks"],  # tell the worker where the tasks live
)
