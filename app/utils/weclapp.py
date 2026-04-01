import requests
from app.core.config import settings


def weclapp_get(path: str, params: dict = None) -> dict:
    url = f"{settings.WECLAPP_API_URL}{path}"
    headers = {"AuthenticationToken": settings.WECLAPP_API_TOKEN}
    response = requests.get(url, headers=headers, params=params)
    response.raise_for_status()
    return response.json()


def weclapp_post(path: str, payload: dict) -> dict:
    url = f"{settings.WECLAPP_API_URL}{path}"
    headers = {"AuthenticationToken": settings.WECLAPP_API_TOKEN}
    response = requests.post(url, headers=headers, json=payload)
    response.raise_for_status()
    return response.json()


def weclapp_put(path: str, payload: dict) -> dict:
    url = f"{settings.WECLAPP_API_URL}{path}"
    headers = {"AuthenticationToken": settings.WECLAPP_API_TOKEN}
    response = requests.put(url, headers=headers, json=payload)
    response.raise_for_status()
    return response.json()


def weclapp_fetch_all(path: str, page_size: int = 1000, extra_params: dict = None) -> list:
    results = []
    page = 1
    while True:
        params = {"pageSize": page_size, "page": page}
        if extra_params:
            params.update(extra_params)
        data = weclapp_get(path, params=params)
        batch = data.get("result", [])
        if not batch:
            break
        results.extend(batch)
        if len(batch) < page_size:
            break
        page += 1
    return results
