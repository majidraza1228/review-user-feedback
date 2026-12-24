import os
import sqlite3
import subprocess
import sys

import pytest

import app as feedbackloop
import seed
from sample_data import FEEDBACK, PRODUCTS

app = feedbackloop.app


@pytest.fixture(autouse=True)
def hosted(tmp_path, monkeypatch):
    """Each test gets its own empty database, running as it would on a host."""
    monkeypatch.setitem(app.config, 'DATABASE', str(tmp_path / 'test.db'))
    monkeypatch.setitem(app.config, 'ADMIN_PASSWORD', 'right-password')
    monkeypatch.setitem(app.config, 'CLIENT_IP_HEADER', 'X-Real-IP')
    monkeypatch.setitem(app.config, 'DEBUG', False)
    feedbackloop.init_db()


@pytest.fixture
def client():
    return app.test_client()


@pytest.fixture
def local(monkeypatch):
    monkeypatch.setitem(app.config, 'DEBUG', True)


def query(sql, *args):
    db = sqlite3.connect(app.config['DATABASE'])
    try:
        rows = db.execute(sql, args).fetchall()
        db.commit()
        return rows
    finally:
        db.close()


@pytest.fixture
def product():
    query("INSERT INTO products (id, name, category, description) VALUES (50, 'My App', 'Tools', 'A real product')")
    return 50


def send(client, product_id=50, ip='1.1.1.1', **changes):
    body = {'product_id': product_id, 'rating': 4, 'comment': 'Useful', 'reviewer_name': 'Ana', **changes}
    return client.post('/api/feedback', json=body, headers={'X-Real-IP': ip})


# Main steps

def test_review_reaches_product_page_home_page_and_admin(client, product):
    response = send(client, comment='Saved me an hour')
    assert response.status_code == 200
    assert response.json['success'] is True

    assert 'Saved me an hour' in client.get('/product/50').text
    assert '(1 review)' in client.get('/').text
    admin = client.get('/admin', auth=('admin', 'right-password')).text
    assert 'Saved me an hour' in admin
    assert 'Real reviews: 1' in admin
    assert 'href="/product/50"' in admin


def test_blank_name_becomes_anonymous(client, product):
    send(client, reviewer_name='  ')
    assert query('SELECT reviewer_name FROM feedback') == [('Anonymous',)]


def test_review_text_is_shown_as_text_not_code(client, product):
    send(client, comment='<script>alert(1)</script>')
    assert '<script>alert(1)</script>' not in client.get('/product/50').text


@pytest.mark.parametrize('changes, message', [
    ({'product_id': None}, 'product_id is required'),
    ({'product_id': 'x'}, 'product_id must be an integer'),
    ({'rating': None}, 'rating is required'),
    ({'rating': 'five'}, 'rating must be an integer'),
    ({'rating': 0}, 'rating must be between 1 and 5'),
    ({'rating': 6}, 'rating must be between 1 and 5'),
    ({'comment': '   '}, 'comment is required'),
    ({'comment': 7}, 'must be text'),
    ({'comment': 'x' * 2001}, '2000 characters'),
    ({'reviewer_name': 'x' * 81}, '80 characters'),
])
def test_bad_input_is_refused_with_a_reason(client, product, changes, message):
    response = send(client, **changes)
    assert response.status_code == 400
    assert message in response.json['error']
    assert query('SELECT COUNT(*) FROM feedback') == [(0,)]


@pytest.mark.parametrize('body', ['', 'not json', '[1]', '"text"'])
def test_body_must_be_a_json_object(client, body):
    response = client.post('/api/feedback', data=body, content_type='application/json')
    assert response.status_code == 400


def test_unknown_product(client):
    assert send(client, product_id=999).status_code == 404
    page = client.get('/product/999')
    assert page.status_code == 404
    assert 'Page not found' in page.text


# Admin page

def test_admin_needs_the_right_password(client):
    assert client.get('/admin').status_code == 401
    assert 'Basic' in client.get('/admin').headers['WWW-Authenticate']
    assert client.get('/admin', auth=('admin', 'wrong')).status_code == 401
    assert client.get('/admin', auth=('admin', 'wröng')).status_code == 401
    assert client.get('/admin', auth=('admin', 'right-password')).status_code == 200


def test_admin_is_off_on_a_host_with_no_password(client, monkeypatch):
    monkeypatch.setitem(app.config, 'ADMIN_PASSWORD', '')
    assert client.get('/admin').status_code == 503


def test_admin_opens_locally_with_no_password(client, monkeypatch, local):
    monkeypatch.setitem(app.config, 'ADMIN_PASSWORD', '')
    assert client.get('/admin').status_code == 200


def test_password_guessing_is_limited_per_visitor(client):
    for _ in range(feedbackloop.MAX_FAILED_LOGINS_PER_WINDOW):
        client.get('/admin', auth=('admin', 'guess'), headers={'X-Real-IP': '6.6.6.6'})
    blocked = client.get('/admin', auth=('admin', 'right-password'), headers={'X-Real-IP': '6.6.6.6'})
    other = client.get('/admin', auth=('admin', 'right-password'), headers={'X-Real-IP': '7.7.7.7'})
    assert blocked.status_code == 429
    assert other.status_code == 200


# Repeat submissions

def test_repeat_reviews_are_limited_per_visitor(client, product):
    for _ in range(feedbackloop.MAX_REVIEWS_PER_WINDOW):
        assert send(client).status_code == 200
    blocked = send(client)
    assert blocked.status_code == 429
    assert 'try again' in blocked.json['error']
    assert send(client, ip='2.2.2.2').status_code == 200
    assert query('SELECT COUNT(*) FROM feedback') == [(feedbackloop.MAX_REVIEWS_PER_WINDOW + 1,)]


def test_limit_ends_and_old_addresses_are_forgotten(client, product):
    for _ in range(feedbackloop.MAX_REVIEWS_PER_WINDOW):
        send(client)
    query("UPDATE attempts SET created_at = datetime('now', '-11 minutes')")
    assert send(client).status_code == 200
    assert query('SELECT COUNT(*) FROM attempts') == [(1,)]


def test_mistakes_do_not_count_towards_the_limit(client, product):
    for _ in range(10):
        send(client, comment='')
    assert send(client).status_code == 200


# Sample data

def test_sample_data_is_labelled_locally(client, local):
    seed.seed()
    assert 'Sample' in client.get('/').text
    assert FEEDBACK[0][3] in client.get(f'/product/{FEEDBACK[0][0]}').text


def test_sample_data_never_appears_on_a_host(client, product):
    seed_rows_beside_real_product()
    send(client)
    home = client.get('/').text
    admin = client.get('/admin', auth=('admin', 'right-password')).text
    assert 'My App' in home
    assert PRODUCTS[0][1] not in home
    assert client.get('/product/1').status_code == 404
    assert send(client, product_id=1).status_code == 404
    assert PRODUCTS[0][1] not in admin
    assert 'Real reviews: 1' in admin


def seed_rows_beside_real_product():
    db = sqlite3.connect(app.config['DATABASE'])
    db.executemany('INSERT INTO products (id, name, category, description, is_sample) VALUES (?,?,?,?,1)', PRODUCTS)
    db.executemany('INSERT INTO feedback (product_id, rating, comment, reviewer_name, is_sample) VALUES (?,?,?,?,1)', FEEDBACK)
    db.commit()
    db.close()


def test_admin_totals_leave_out_samples_locally(client, monkeypatch, local):
    seed.seed()
    send(client, product_id=1, rating=1)
    admin = client.get('/admin', auth=('admin', 'right-password')).text
    assert 'Real reviews: 1<' in admin
    assert 'Average rating: 1.0' in admin


def test_older_database_is_upgraded_without_losing_reviews(tmp_path, monkeypatch):
    path = str(tmp_path / 'old.db')
    db = sqlite3.connect(path)
    db.executescript('''
        CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, category TEXT, description TEXT,
                               created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE feedback (id INTEGER PRIMARY KEY, product_id INTEGER, rating INTEGER, comment TEXT,
                               reviewer_name TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
    ''')
    db.executemany('INSERT INTO products (id, name, category, description) VALUES (?,?,?,?)', PRODUCTS)
    db.executemany('INSERT INTO feedback (product_id, rating, comment, reviewer_name) VALUES (?,?,?,?)', FEEDBACK)
    db.execute("INSERT INTO feedback (product_id, rating, comment, reviewer_name) VALUES (1, 3, 'Mine', 'Syed')")
    db.commit()
    db.close()

    monkeypatch.setitem(app.config, 'DATABASE', path)
    feedbackloop.init_db()
    feedbackloop.init_db()

    assert query('SELECT COUNT(*) FROM products WHERE is_sample = 1') == [(len(PRODUCTS),)]
    assert query('SELECT COUNT(*) FROM feedback WHERE is_sample = 1') == [(len(FEEDBACK),)]
    assert query('SELECT comment FROM feedback WHERE is_sample = 0') == [('Mine',)]


# Commands

def test_commands(tmp_path, client):
    run = app.test_cli_runner().invoke
    assert '/product/1' in run(args=['add-product', 'My App', 'Tools', 'What it does']).output
    assert 'My App' in client.get('/').text

    send(client, product_id=1)
    assert run(args=['remove-product', '1']).exit_code != 0

    copy = str(tmp_path / 'copy.db')
    assert run(args=['backup', copy]).exit_code == 0
    assert run(args=['backup', copy]).exit_code != 0
    db = sqlite3.connect(copy)
    assert db.execute('SELECT comment FROM feedback').fetchall() == [('Useful',)]
    db.close()

    assert run(args=['delete-review', '1']).exit_code == 0
    assert run(args=['delete-review', '1']).exit_code != 0
    assert run(args=['remove-product', '1']).exit_code == 0
    assert query('SELECT COUNT(*) FROM products') == [(0,)]


# Hosting

def test_host_refuses_to_start_without_a_kept_disk(tmp_path):
    result = start_host(tmp_path / 'missing' / 'database.db')
    assert result.returncode != 0
    assert 'Attach a volume' in result.stderr


def test_host_starts_and_creates_the_database(tmp_path):
    result = start_host(tmp_path / 'database.db')
    assert result.returncode == 0, result.stderr
    assert (tmp_path / 'database.db').exists()


def start_host(database):
    return subprocess.run(
        [sys.executable, '-c', 'import wsgi_app'],
        cwd=feedbackloop.BASE_DIR, env={**os.environ, 'DATABASE_PATH': str(database)},
        capture_output=True, text=True
    )
