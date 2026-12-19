from sqlalchemy.orm import Mapped, DeclarativeBase, mapped_column, relationship
from sqlalchemy import ForeignKey, Text
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

class Base(DeclarativeBase):
    pass

class UserDB(Base):
    __tablename__ = 'users'

    user_id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(Text())

    def __repr__(self) -> str:
        return f'User(id={self.user_id},username={self.username})'


engine = create_engine("sqlite:///practice.db")

session = Session(engine)

stmt = select(UserDB).where(UserDB.user_id > 1)
for user in session.scalars(stmt):
    print(user)
