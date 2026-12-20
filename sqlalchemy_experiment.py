from sqlalchemy.dialects.mysql import insert
from sqlalchemy.orm import Mapped, DeclarativeBase, mapped_column, relationship
from sqlalchemy import ForeignKey, Text
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from typing import Optional


class Base(DeclarativeBase):
    pass

class UserDB(Base):
    __tablename__ = 'users'

    user_id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(Text())

    def __repr__(self) -> str:
        return f'User(id={self.user_id},username={self.username})'

class IssueDB(Base):
    __tablename__ = 'issues'

    id: Mapped[int] = mapped_column(primary_key=True)
    description: Mapped[str] = mapped_column(Text())
    priority: Mapped[str] = mapped_column(Text())
    project_id: Mapped[int] = mapped_column(ForeignKey('projects.project_id'))
    stage: Mapped[str] = mapped_column(Text())
    author_id: Mapped[int] = mapped_column(ForeignKey('users.user_id'))
    assignee_id: Mapped[Optional[int]] = mapped_column(ForeignKey('users.user_id'))
    discovery_date: Mapped[str] = mapped_column(Text())
    correction_start_date: Mapped[Optional[str]]
    resolved_date: Mapped[Optional[str]]

    def __repr__(self) -> str:
        return f'Issue(id={self.id},description={self.description},priority={self.priority},project_id={self.project_id},stage={self.stage},author_id={self.author_id},assignee_id={self.assignee_id},discovery_date={self.discovery_date},correction_start_date={self.correction_start_date},resolved_date={self.resolved_date})'

class ProjectDB(Base):
    __tablename__ = 'projects'

    project_id: Mapped[int] = mapped_column(primary_key=True)
    repository: Mapped[str] = mapped_column(Text())

    def __repr__(self) -> str:
        return f'Project(project_id={self.project_id},repository={self.repository})'

class ProjectMemberDB(Base):
    __tablename__ = 'project_members'

    project_id: Mapped[int] = mapped_column(ForeignKey('projects.project_id'),primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.user_id'),primary_key=True)
    role: Mapped[str] = mapped_column(Text(),primary_key=True)

    def __repr__(self) -> str:
        return f'project member(project_id={self.project_id},user_id={self.user_id},role={self.role})'


engine = create_engine("sqlite:///practice.db")

with Session(engine) as session:
    stmt = select(UserDB).where(UserDB.user_id > 1)
    for user in session.scalars(stmt):
        print(user)

with Session(engine) as session:
    res = select(IssueDB)
    for issue in session.scalars(res):
        print(issue)

with Session(engine) as session:
    spongebob = UserDB(
        username='Bob'
    )
    session.add(spongebob)
    session.commit()

with Session(engine) as session:
    stmt = select(UserDB)
    for user in session.scalars(stmt):
        print(user)