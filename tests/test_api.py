
from fastapi.testclient import TestClient
import pandas as pd
import io

from api import app

client = TestClient(app)


def make_csv(data):
    return data.encode("utf-8")


def test_home_endpoint():
    response = client.get("/")
    assert response.status_code == 200


def test_analyze_rejects_empty_csv():
    response = client.post(
        "/analyze",
        files={"file": ("empty.csv", make_csv(""), "text/csv")}
    )
    assert response.status_code in (400, 422, 500)


def test_analyze_rejects_invalid_csv():
    response = client.post(
        "/analyze",
        files={"file": ("invalid.csv", make_csv("hello,world\n1,2"), "text/csv")}
    )
    assert response.status_code >= 400


def test_history_endpoint():
    response = client.get("/history")
    assert response.status_code == 200
