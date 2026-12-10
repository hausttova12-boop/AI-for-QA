import requests
import pytest

BASE_URL = "https://jsonplaceholder.typicode.com"

def test_get_post_by_id():
    response = requests.get(f"{BASE_URL}/posts/1")
    assert response.status_code == 200, "Expected status code 200"
    data = response.json()
    assert isinstance(data['userId'], int), "userId must be an integer"
    assert isinstance(data['id'], int), "id must be an integer"
    assert isinstance(data['title'], str) and data['title'], "title must be a non-empty string"
    assert isinstance(data['body'], str) and data['body'], "body must be a non-empty string"

def test_get_posts_by_user_id():
    response = requests.get(f"{BASE_URL}/posts?userId=1")
    assert response.status_code == 200, "Expected status code 200"
    data = response.json()
    assert isinstance(data, list), "Response must be a list"
    assert len(data) == 10, "List must contain exactly 10 items"
    for item in data:
        assert item['userId'] == 1, "All items must have userId == 1"

def test_create_post():
    payload = {
        "title": "foo",
        "body": "bar",
        "userId": 1
    }
    response = requests.post(f"{BASE_URL}/posts", json=payload)
    assert response.status_code == 201, "Expected status code 201"
    data = response.json()
    assert data['title'] == payload['title'], "Echoed title must match"
    assert data['body'] == payload['body'], "Echoed body must match"
    assert data['userId'] == payload['userId'], "Echoed userId must match"
    assert isinstance(data['id'], int), "id must be an integer"
    assert data['id'] == 101, "id must be 101"
