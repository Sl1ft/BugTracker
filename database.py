import sqlite3
from models import *
from datetime import date


def dict_factory(cursor, row):
    fields = [column[0] for column in cursor.description]
    return {key: value for key, value in zip(fields, row)}

def get_db():
    con = sqlite3.connect('practice.db', check_same_thread=False)
    try:
        con.execute('PRAGMA foreign_keys = ON')
        con.row_factory = dict_factory

        yield con
    finally:
        con.close()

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