import sqlite3
from typing import Optional
from fastapi import FastAPI, HTTPException
from enum import Enum

from fastapi import Depends
from pydantic import BaseModel, field_validator
from datetime import date


class User(BaseModel):
    user_id: int
    username: str
    projects: list[int]

class Priority(Enum):
    low = 'Низкий'
    medium = 'Средний'
    high = 'Высокий'
    critical = 'Чрезвычайный'

class Stage(Enum):
    open = 'Открыта'
    in_progress = 'В работе'
    resolved = 'Решена'
    closed = 'Закрыта'

class Issue(BaseModel):
    id: int
    description: str
    priority: Priority
    project_id: int
    stage: Stage
    author_id: int
    assignee_id: int | None = None

class IssueCreate(BaseModel):
    description: str
    priority: Priority
    project_id: int
    author_id: int

class IssuePatch(BaseModel):
    stage: Optional[Stage] = None
    assignee_id: Optional[int] = None

    @field_validator("stage")
    @classmethod
    def stage_not_none(cls, value):
        if value is None:
            raise ValueError("stage cannot be null")
        else:
            return value

def get_db():
    con = sqlite3.connect('practice.db', check_same_thread=False)
    try:
        con.execute('PRAGMA foreign_keys = ON')
        con.row_factory = dict_factory

        yield con
    finally:
        con.close()

def dict_factory(cursor, row):
    fields = [column[0] for column in cursor.description]
    return {key: value for key, value in zip(fields, row)}

def row_to_issue(dct: dict) -> Issue:
    dct2 = {**dct, 'stage': Stage[dct['stage']], 'priority': Priority[dct['priority']]}
    return Issue(**dct2)

def get_issue_by_id(issue_id: int, con):
    cur = con.cursor()

    res = cur.execute("Select * From issues Where id = ?", (issue_id,))
    row = res.fetchone()
    if row is None:
        return None

    return row_to_issue(row)

def create_issue(description: str, priority: Priority, project_id: int, author_id: int, con) -> int:
    cur = con.cursor()

    cur.execute('''Insert into issues (description,priority,project_id,author_id,stage,discovery_date)
                    Values (?,?,?,?,?,?)''', (description,priority.name,project_id,author_id,'open',date.today().isoformat()))
    con.commit()
    return cur.lastrowid

def update_issue_stage(issue_id:int, new_stage: Stage, con) -> Issue | None:
    cur = con.cursor()

    cur.execute('''Update issues
                    Set stage = ?
                    Where id = ?''',(new_stage.name,issue_id))
    if cur.rowcount > 0:
        con.commit()
        return get_issue_by_id(issue_id,con)

    con.rollback() #Откат строк если что-то пошло не так
    return None

def update_issue_assignee(issue_id: int, new_assignee_id: int | None, con) -> Issue | None:
    cur = con.cursor()

    cur.execute('''Update issues
                    Set assignee_id = ?
                    Where id = ?''',(new_assignee_id,issue_id))
    if cur.rowcount > 0:
        con.commit()
        return get_issue_by_id(issue_id,con)

    con.rollback() # Откат строк если что-то пошло не так
    return None

def fetch_issues(con, project_id: Optional[int] = None, stage: Optional[Stage] = None) -> list[Issue]:
    cur = con.cursor()

    conditions = []
    values = []

    if project_id is not None:
        conditions.append('project_id = ?')
        values.append(project_id)

    if stage is not None:
        conditions.append('stage = ?')
        values.append(stage.name)

    query = 'Select * From issues'
    if conditions:
        query += ' Where ' + ' And '.join(conditions)

    res = []
    for row in cur.execute(query, values):
        issue = row_to_issue(row)
        res.append(issue)
    return res

def project_exists(project_id: int, con) -> bool:
    cur = con.cursor()

    project = cur.execute('Select 1 From projects Where project_id = ?', (project_id,)).fetchone()
    if project:
        return True
    return False

def user_exists(user_id: int, con) -> bool:
    cur = con.cursor()

    user = cur.execute('Select 1 From users Where user_id = ?', (user_id,)).fetchone()

    if user:
        return True
    return False

def user_in_project(user_id: int, project_id: int, con) -> bool:
    cur = con.cursor()

    result = cur.execute('Select 1 From project_members Where user_id = ? And project_id = ?', (user_id, project_id)).fetchone()

    if result:
        return True
    return False


app = FastAPI()

@app.get("/issues")
async def get_issues(project_id: Optional[int] = None, stage: Optional[Stage] = None, con = Depends(get_db)) -> list[Issue] :
    if project_id is not None:
        if not project_exists(project_id,con):
            raise HTTPException(status_code=404,detail='ProjectNotFound')
    res = fetch_issues(con, project_id, stage)
    return res

@app.get("/issues/{issue_id}")
async def get_issue(issue_id: int, con = Depends(get_db)) -> Issue:
    res = get_issue_by_id(issue_id,con)

    if res is not None:
        return res

    raise HTTPException(status_code=404,detail='IssueNotFound')

@app.post('/issues', status_code=201)
async def add_issue(issue: IssueCreate, con = Depends(get_db)) -> Issue:
    if not user_exists(issue.author_id,con):
        raise HTTPException(status_code=404, detail='UserNotFound')
    if not project_exists(issue.project_id, con):
        raise HTTPException(status_code=404, detail='ProjectNotFound')
    if not user_in_project(issue.author_id,issue.project_id,con):
        raise HTTPException(status_code=422, detail='UserNotInProject')


    new_issue = create_issue(issue.description, issue.priority, issue.project_id, issue.author_id, con)
    return get_issue_by_id(new_issue, con)

@app.patch('/issues/{issue_id}')
async def patch_issue(issue_id: int, patch: IssuePatch, con = Depends(get_db)) -> Issue:

    update_data = patch.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(status_code=422, detail='EmptyBody')
    else:
        if update_data.get('assignee_id') is not None:
            if not user_exists(update_data.get('assignee_id'),con):
                raise HTTPException(status_code=404, detail='UserNotFound')


        issue = get_issue_by_id(issue_id, con)
        if issue is not None:
            if update_data.get('assignee_id') is not None:
                if not user_in_project(update_data.get('assignee_id'), issue.project_id, con):
                    raise HTTPException(status_code=422, detail='UserNotInProject')
            if 'assignee_id' in update_data:
                issue = update_issue_assignee(issue_id,update_data['assignee_id'],con)
            if 'stage' in update_data:
                issue = update_issue_stage(issue_id,update_data['stage'],con)
            return issue
    raise HTTPException(status_code=404,detail='IssueNotFound')
