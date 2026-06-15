"""Base declarativa do SQLAlchemy. Todos os modelos herdam desta classe."""
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
