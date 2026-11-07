import pytest


@pytest.fixture
def orders():
    return [
        {"order_id": "O000004", "region": "West", "revenue": 224.1},
        {"order_id": "O000005", "region": "East", "revenue": 29.99},
        {"order_id": "O000009", "region": "West", "revenue": 179.0},
        {"order_id": "O000062", "region": "West", "revenue": 21.5},
    ]
