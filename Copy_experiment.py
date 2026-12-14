from datetime import date
import sqlite3
from main import Stage, Priority, Issue



def dict_factory(cursor,row):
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

def update_issue_stage(issue_id:int,new_stage: Stage,con) -> Issue | None:
    cur = con.cursor()

    cur.execute('''Update issues
                    Set stage = ?
                    Where id = ?''',(new_stage.name,issue_id))
    if cur.rowcount > 0:
        con.commit()
        return get_issue_by_id(issue_id,con)

    con.rollback() #Откат строк если что-то пошло не так
    return None


con = sqlite3.connect(r"practice.db")
con.row_factory = dict_factory
con.execute("PRAGMA foreign_keys = ON")  # Подключение внешних ключей для нашей таблицы через передачу данных в питоне

cur = con.cursor()

res = cur.execute("Select * From issues Where project_id = ?", (1,))
print(res.fetchall())

print(get_issue_by_id(1,con))
print(update_issue_stage(1,Stage.closed,con))
con.close()