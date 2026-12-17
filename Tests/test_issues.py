import sqlite3
from main import app
from database import get_db,dict_factory
import shutil
import pytest
from fastapi.testclient import TestClient


client = TestClient(app)

@pytest.fixture(autouse=True)
def isolated_db(tmp_path):
    shutil.copyfile('practice_clean.db', tmp_path / 'test.db')
    def get_test_db():
        con = sqlite3.connect(tmp_path/'test.db', check_same_thread=False)
        try:
            con.row_factory = dict_factory
            con.execute('PRAGMA foreign_keys = ON')
            yield con
        finally:
            con.close()
    app.dependency_overrides[get_db] = get_test_db
    yield
    app.dependency_overrides.clear()

class TestCorrectRequests:
    def test_read_issue(self):
        response = client.get('/issues/1')
        assert response.status_code == 200
        assert response.json()['id'] == 1

    def test_read_wrong_issue(self):
        response = client.get('/issues/9999')
        assert response.status_code == 404
        assert response.json() == {
      "detail": "IssueNotFound"
    }

    def test_post_issue(self):
        response = client.post('/issues',json={'description': 'Ошибка тест 1', 'priority': 'Высокий', 'project_id': 2, 'author_id': 3})
        assert response.status_code == 201
        assert response.json()['stage'] == 'Открыта'
        assert response.json()['description'] == 'Ошибка тест 1'

    def test_len_issues(self):
        assert len(client.get('/issues').json()) == 4

    def test_issue_changes_stage(self):
        response = client.patch('/issues/1',json={"stage": "Открыта"})
        assert response.status_code == 200
        assert response.json()["stage"] == "Открыта"

    def test_check_issue_stage(self):
        response = client.get("/issues/1")
        assert response.status_code == 200
        assert response.json()["stage"] == "Закрыта"

    def test_filter_by_project(self):
        response = client.get("/issues", params={"project_id": 3})
        assert response.status_code == 200
        assert len(response.json()) == 2
        for issue in response.json():
            assert issue["project_id"] == 3

    def test_filter_by_project_and_stage(self):
        response = client.get("/issues",params={"project_id": 2, "stage": "Открыта"})
        assert response.status_code == 200
        assert len(response.json()) == 1
        for issue in response.json():
            assert issue["project_id"] == 2 and issue["stage"] == "Открыта"

    def test_patch_issues_stage_to_none(self):
        response = client.patch("/issues/1", json={"stage": None})
        assert response.status_code == 422
        response = client.get("/issues/1")
        assert response.json()["stage"] == "Закрыта"

class TestWrongRequests:

    @pytest.mark.parametrize("issue_id, body, expected_code",[
        (999,{"stage":"Открыта"},404),
        (1,{"stage":"Сломана"},422),
        (1,{},422),

    ], ids=["issue_doesnt_exist", "wrong_stage", "empty_body"])
    def test_patch_issue_invalid_request(self,issue_id, body, expected_code):
        response = client.patch(f"/issues/{issue_id}", json=body)
        assert response.status_code == expected_code

    @pytest.mark.parametrize("body, expected_code", [
        ({'description': 'Ошибка тест 1', 'priority': 'Неправильный', 'project_id': 2, 'author_id': 3}, 422),
        ({'description': 'Ошибка тест 1', 'priority': 'Высокий', 'project_id': 2, 'author_id': 124}, 404),
        ({ 'priority': 'Высокий', 'project_id': 2, 'author_id': 1}, 422),
        ({'description': 'Ошибка тест 1', 'priority': 'Высокий', 'project_id': 2, 'author_id': 1},422)
    ], ids=["wrong_priority", "author_doesnt_exist", "not_full_object","author_not_in_project"])
    def test_wrong_post_issue(self,body, expected_code):
        response = client.post("/issues", json=body)
        assert response.status_code == expected_code

    @pytest.mark.parametrize("query,expected_code",[
        ({"project_id": 999},404),
        ({"stage": "Неправильный"},422)
    ], ids=["project_not_found", "wrong_stage"])
    def test_wrong_get_filter_issue(self,query,expected_code):
        response = client.get("/issues",params=query)
        assert response.status_code == expected_code


class TestAssigneeTests:
    def test_assignee_patch(self):
        response = client.patch("/issues/2", json={"assignee_id": 3})
        assert response.json()['assignee_id'] == 3
        assert response.status_code == 200
        response = client.get("/issues/2")
        assert response.json()['assignee_id'] == 3

    @pytest.mark.parametrize("assignee_id, status_code", [
        (999,404),
        (1,422)
    ],ids=["user_not_found","user_not_in_the_project"])
    def test_wrong_assignee_patch_request(self,assignee_id,status_code):
        response = client.patch("/issues/2", json={"assignee_id": assignee_id})
        print(response.json())
        assert response.status_code == status_code

    def test_check_stage_after_assignee_patch(self):
        response = client.patch("/issues/3", json={"stage": "Решена"})
        assert response.json()["assignee_id"] == 1
        assert response.json()["stage"] == "Решена"
        assert response.status_code == 200

    def test_check_null_assignee(self):
        response = client.patch("/issues/4", json={"assignee_id":None})
        assert response.status_code == 200
        assert response.json()["assignee_id"] is None
        assert response.json()["stage"] == "В работе"
        response = client.get("/issues/4")
        assert response.json()["assignee_id"] is None