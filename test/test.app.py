# tests/test_app.py
import os
import tempfile
import pytest
from app import app, init_db, DATABASE

@pytest.fixture
def client(tmp_path, monkeypatch):
    dbfile = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE", str(dbfile))
    # re-import app module DB init
    from importlib import reload
    import app as appmod
    reload(appmod)
    appmod.init_db()
    appmod.app.config['TESTING'] = True
    client = appmod.app.test_client()
    yield client

def test_register_and_login(client):
    rv = client.post('/register', data={
        'name':'Test',
        'email':'t@test.local',
        'phone':'+100',
        'password':'pass123'
    }, follow_redirects=True)
    assert b'Account created' in rv.data or b'Please login' in rv.data

    rv2 = client.post('/login', data={'email':'t@test.local','password':'pass123'}, follow_redirects=True)
    assert b'Logged in' in rv2.data or b'Welcome' in rv2.data

def test_apply_loan_requires_login(client):
    rv = client.get('/apply_loan', follow_redirects=True)
    # should redirect to login
    assert b'Login' in rv.data
