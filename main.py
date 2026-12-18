from fastapi import FastAPI, HTTPException
from fastapi import Depends
from database import get_db,get_issue_by_id,project_exists,fetch_issues,user_exists,user_in_project,create_issue,update_issue_stage,update_issue_assignee
from models import Issue,Stage,IssueCreate,IssuePatch
from typing import Optional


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
