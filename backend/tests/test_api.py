import json
import pytest

import backend.app as app_mod
from backend.app import app as flask_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Isolate DATA_FILE per test run to avoid touching the repository data file
    data_file = tmp_path / "food_data.json"
    monkeypatch.setattr(app_mod, "DATA_FILE", str(data_file))

    # Ensure any prior state is isolated
    with flask_app.test_client() as client:
        yield client


def test_health(client):
    rv = client.get('/api/health')
    assert rv.status_code == 200
    data = rv.get_json()
    assert data['status'] == 'ok'


def test_add_get_delete_food(client):
    new = {"name": "TestMilk", "storageType": "fridge", "quantity": 1}
    rv = client.post('/api/foods', json=new)
    assert rv.status_code == 201
    created = rv.get_json()
    assert 'id' in created

    rv = client.get('/api/foods')
    foods = rv.get_json()
    assert any(f['id'] == created['id'] for f in foods)

    rv = client.delete(f"/api/foods/{created['id']}")
    assert rv.status_code == 200

    rv = client.get('/api/foods')
    foods = rv.get_json()
    assert all(f['id'] != created['id'] for f in foods)


def test_update_food(client):
    rv = client.post('/api/foods', json={"name": "Updatable", "quantity": 1})
    created = rv.get_json()
    fid = created['id']

    rv = client.put(f"/api/foods/{fid}", json={"quantity": 5})
    assert rv.status_code == 200
    updated = rv.get_json()
    assert updated.get('quantity') == 5


def test_recommendations(client):
    # Add a food and a recipe that references it
    client.post('/api/foods', json={"name": "Tomato", "quantity": 2})
    client.post('/api/recipes', json={"name": "Tomato Soup", "ingredients": ["Tomato", "Water"]})

    rv = client.get('/api/recommendations')
    assert rv.status_code == 200
    recs = rv.get_json()
    assert isinstance(recs, list)


def test_meal_nutrition(client):
    # Create a food with nutrition values
    rv = client.post('/api/foods', json={"name": "Banana", "quantity": 1, "nutrition": {"calories": 100, "protein": 1}})
    f = rv.get_json()

    rv = client.post('/api/meals', json={"foods": [{"id": f['id'], "quantity": 2}]})
    assert rv.status_code == 201
    meal = rv.get_json()
    assert meal['nutrition']['calories'] == 200
