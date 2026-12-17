from sqlalchemy import Boolean, Column, DateTime, Integer, String, func  # column types + func (DB functions)

from app.database import Base  # the parent class from database.py


class Drivers(Base):  # one class = one table (like a Mongoose model)
    __tablename__ = "Drivers"  # real table name inside the database

    id = Column(Integer, primary_key=True, index=True)  # unique number, auto 1, 2, 3...; index = fast search
    name = Column(String(100), nullable=False)  # text up to 100 chars; nullable=False = required
    phone = Column(String(20), nullable=True)  # text up to 20 chars; nullable=True = optional
    van_reg = Column(String(10), nullable=True)  # van number plate like "AB12 CDE", optional
    email = Column(String(120), nullable=True)  # new column: optional email
    is_active = Column(Boolean, nullable=False, default=True, server_default="1")  # True/False, starts as True
    is_deleted = Column(Boolean, nullable=False, default=False, server_default="0")  # soft delete flag, starts False
    welcome_sent_at = Column(DateTime, nullable=True)  # text up to 100 chars; nullable=False = required
    created_at = Column(DateTime, nullable=False, server_default=func.now())  # time row was made, DB fills it
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())  # time of last change

    def __repr__(self):  # how a driver looks when printed
        return f"<Driver id={self.id} name={self.name!r}>"  # e.g. <Driver id=1 name='Sam'>
