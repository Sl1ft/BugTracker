import requests
from requests import HTTPError, Timeout, RequestException, ConnectionError, Response
from requests.exceptions import MissingSchema
from enum import Enum

DEFAULT_TIMEOUT = 5

class Stages(Enum):
    found = 'Найдена'
    resolving = 'Решается'
    resolved = 'Решена'
    closed = 'Закрыта'


def api_request(link: str, timeout: int | float = DEFAULT_TIMEOUT, params: dict | None = None) -> Response:
    answer = requests.get(link, timeout=timeout, params=params)
    answer.raise_for_status()

    return answer


def try_api_request(link: str, timeout: int | float = DEFAULT_TIMEOUT, params: dict | None = None) -> Response | None:
    try:
        response = api_request(link, timeout, params)
    except HTTPError as er:
        print(f'Ошибка {er.response.status_code}')
    except Timeout:
        print('timeout')
    except ConnectionError:
        print('Не удалось подключиться к сайту, возможно его не существует')
    except MissingSchema:
        print('Неправильный url')
    except RequestException as er:
        print(f'Ошибка в написании запроса {er}')

    else:
        return response

    return None

def api_post(link: str, data: dict | list, timeout: int | float = DEFAULT_TIMEOUT) -> Response:
    send = requests.post(link, json=data, timeout=timeout)
    send.raise_for_status()
    return send


def try_api_post(link: str, data: dict | list, timeout: int | float = DEFAULT_TIMEOUT) -> Response | None:
    try:
        send = api_post(link, data, timeout)
    except Timeout:
        print('Timeout')
    except HTTPError as er:
        print(f'Ошибка {er.response.status_code}')
    except ConnectionError as er:
        print('Ошибка подключения к интернету или такого сайта нет')
        print(type(er).__name__)
    except MissingSchema:
        print('Ошибка в написании url')
    except RequestException as er:
        print(f'Ошибка в написании запроса {er}')
    else:
        return send
    return None

test = try_api_request('http://127.0.0.1:8000/issues/3')
if test is not None:
    print(test.json())

test2 = try_api_request('http://127.0.0.1:8000/issues')
print(test2.text)

test3 = try_api_post('http://127.0.0.1:8000/issues',data = {'description': 'Ошибка тест 1', 'priority': 'Высокий', 'project_id': 2, 'author_id': 3})
if test3 is not None:
    print(test3.text)
    print(test3.status_code)

test4 = try_api_request('http://127.0.0.1:8000/issues?stage=open&project_id=2')
if test4 is not None:
    print(test4.text)

