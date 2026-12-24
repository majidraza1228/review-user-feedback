import hmac
import os
import sqlite3

import click
from flask import Flask, Response, g, jsonify, render_template, request

from sample_data import FEEDBACK as SAMPLE_FEEDBACK
from sample_data import PRODUCTS as SAMPLE_PRODUCTS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
app.config.update(
    DATABASE=os.environ.get('DATABASE_PATH', os.path.join(BASE_DIR, 'database.db')),
    ADMIN_PASSWORD=os.environ.get('ADMIN_PASSWORD', ''),
    # Behind a host's proxy every visitor shares one address. Set this to the
    # header the host fills in with the visitor's real address.
    CLIENT_IP_HEADER=os.environ.get('CLIENT_IP_HEADER', ''),
    MAX_CONTENT_LENGTH=32 * 1024,
)

LIMIT_WINDOW_MINUTES = 10
MAX_REVIEWS_PER_WINDOW = 5
MAX_FAILED_LOGINS_PER_WINDOW = 10
MAX_COMMENT_LENGTH = 2000
MAX_NAME_LENGTH = 80


# ── Database ────────────────────────────────────────────────────────────────

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(app.config['DATABASE'])
        db.row_factory = sqlite3.Row
    return db


@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


def init_db():
    """Create missing tables and upgrade older databases. Safe to run repeatedly."""
    with app.app_context():
        db = get_db()
        with app.open_resource('schema.sql', mode='r') as f:
            db.executescript(f.read())
        add_sample_markers(db)
        db.commit()


def add_sample_markers(db):
    """Databases made before is_sample existed: add it and mark the known sample rows."""
    def missing(table):
        return 'is_sample' not in [c['name'] for c in db.execute(f'PRAGMA table_info({table})')]

    if missing('products'):
        db.execute('ALTER TABLE products ADD COLUMN is_sample INTEGER NOT NULL DEFAULT 0')
        db.executemany(
            'UPDATE products SET is_sample = 1 WHERE id = ? AND name = ? AND category = ? AND description = ?',
            SAMPLE_PRODUCTS
        )
    if missing('feedback'):
        db.execute('ALTER TABLE feedback ADD COLUMN is_sample INTEGER NOT NULL DEFAULT 0')
        db.executemany(
            '''UPDATE feedback SET is_sample = 1
               WHERE product_id = ? AND rating = ? AND comment = ? AND reviewer_name = ?''',
            SAMPLE_FEEDBACK
        )


def sample_limit():
    """Highest is_sample value to show: samples appear only in local mode (python app.py)."""
    return 1 if app.debug else 0


# ── Limits ──────────────────────────────────────────────────────────────────

def client_address():
    header = app.config['CLIENT_IP_HEADER']
    return (header and request.headers.get(header)) or request.remote_addr or 'unknown'


def recent_attempts(db, kind):
    """Count this visitor's attempts in the window, and forget older addresses."""
    db.execute(
        "DELETE FROM attempts WHERE created_at <= datetime('now', ?)",
        (f'-{LIMIT_WINDOW_MINUTES} minutes',)
    )
    return db.execute(
        'SELECT COUNT(*) FROM attempts WHERE kind = ? AND address = ?',
        (kind, client_address())
    ).fetchone()[0]


def record_attempt(db, kind):
    db.execute('INSERT INTO attempts (kind, address) VALUES (?, ?)', (kind, client_address()))


# ── Pages ───────────────────────────────────────────────────────────────────

@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404


@app.route('/')
def index():
    db = get_db()
    products = db.execute('''
        SELECT
            p.id,
            p.name,
            p.category,
            p.description,
            p.is_sample,
            ROUND(AVG(f.rating), 1) as avg_rating,
            COUNT(f.id) as review_count
        FROM products p
        LEFT JOIN feedback f ON p.id = f.product_id AND f.is_sample <= :limit
        WHERE p.is_sample <= :limit
        GROUP BY p.id
        ORDER BY p.name
    ''', {'limit': sample_limit()}).fetchall()
    return render_template('index.html', products=products)


@app.route('/product/<int:product_id>')
def product(product_id):
    db = get_db()
    product = db.execute(
        'SELECT * FROM products WHERE id = ? AND is_sample <= ?', (product_id, sample_limit())
    ).fetchone()

    if product is None:
        return render_template('404.html'), 404

    reviews = db.execute('''
        SELECT rating, comment, reviewer_name, created_at, is_sample
        FROM feedback
        WHERE product_id = ? AND is_sample <= ?
        ORDER BY created_at DESC, id DESC
    ''', (product_id, sample_limit())).fetchall()

    avg_rating = None
    if reviews:
        avg_rating = round(sum(r['rating'] for r in reviews) / len(reviews), 1)

    return render_template(
        'product.html',
        product=product,
        reviews=reviews,
        avg_rating=avg_rating,
        max_comment=MAX_COMMENT_LENGTH,
        max_name=MAX_NAME_LENGTH
    )


def admin_refusal(db):
    """Return a response that keeps this visitor out of /admin, or None to let them in."""
    password = app.config['ADMIN_PASSWORD']
    if not password:
        if app.debug:
            return None  # local mode: python app.py on your own computer
        return Response('The admin page is off. Set ADMIN_PASSWORD to turn it on.\n',
                        503, mimetype='text/plain')

    if recent_attempts(db, 'login') >= MAX_FAILED_LOGINS_PER_WINDOW:
        db.commit()
        return Response('Too many failed sign-ins. Try again later.\n', 429,
                        {'Retry-After': str(LIMIT_WINDOW_MINUTES * 60)}, mimetype='text/plain')

    given = request.authorization.password if request.authorization else None
    if given is not None and hmac.compare_digest(given.encode(), password.encode()):
        db.commit()
        return None

    if given is not None:
        record_attempt(db, 'login')
    db.commit()
    return Response('Sign in to see this page.\n', 401,
                    {'WWW-Authenticate': 'Basic realm="FeedbackLoop admin", charset="UTF-8"'},
                    mimetype='text/plain')


@app.route('/admin')
def admin():
    db = get_db()
    refusal = admin_refusal(db)
    if refusal is not None:
        return refusal

    feedback = db.execute('''
        SELECT
            f.id,
            f.product_id,
            p.name as product_name,
            f.reviewer_name,
            f.rating,
            f.comment,
            f.created_at,
            f.is_sample
        FROM feedback f
        JOIN products p ON f.product_id = p.id
        WHERE f.is_sample <= ?
        ORDER BY f.created_at DESC, f.id DESC
    ''', (sample_limit(),)).fetchall()

    # Real reviews only, whatever is on screen
    totals = db.execute('''
        SELECT
            COUNT(*) as reviews,
            COALESCE(SUM(created_at > datetime('now', '-7 days')), 0) as last_week,
            ROUND(AVG(rating), 1) as avg_rating
        FROM feedback
        WHERE is_sample = 0
    ''').fetchone()

    response = app.make_response(render_template('admin.html', feedback=feedback, totals=totals))
    response.headers['Cache-Control'] = 'no-store'
    return response


# ── API ─────────────────────────────────────────────────────────────────────

@app.route('/api/feedback', methods=['POST'])
def submit_feedback():
    data = request.get_json(silent=True)
    if not data or not isinstance(data, dict):
        return jsonify({'error': 'JSON body required'}), 400

    product_id = data.get('product_id')
    rating = data.get('rating')
    comment = data.get('comment') or ''
    reviewer_name = data.get('reviewer_name') or ''

    if product_id is None:
        return jsonify({'error': 'product_id is required'}), 400

    if not isinstance(product_id, int):
        return jsonify({'error': 'product_id must be an integer'}), 400

    if rating is None:
        return jsonify({'error': 'rating is required'}), 400

    try:
        rating = int(rating)
    except (TypeError, ValueError, OverflowError):
        return jsonify({'error': 'rating must be an integer'}), 400

    if not (1 <= rating <= 5):
        return jsonify({'error': 'rating must be between 1 and 5'}), 400

    if not isinstance(comment, str) or not isinstance(reviewer_name, str):
        return jsonify({'error': 'comment and reviewer_name must be text'}), 400

    comment = comment.strip()
    reviewer_name = reviewer_name.strip() or 'Anonymous'

    if not comment:
        return jsonify({'error': 'comment is required'}), 400

    if len(comment) > MAX_COMMENT_LENGTH:
        return jsonify({'error': f'comment must be {MAX_COMMENT_LENGTH} characters or fewer'}), 400

    if len(reviewer_name) > MAX_NAME_LENGTH:
        return jsonify({'error': f'name must be {MAX_NAME_LENGTH} characters or fewer'}), 400

    db = get_db()
    # Take the write lock before counting, so simultaneous requests can't all slip under the limit
    db.execute('BEGIN IMMEDIATE')

    product = db.execute(
        'SELECT id FROM products WHERE id = ? AND is_sample <= ?', (product_id, sample_limit())
    ).fetchone()

    if product is None:
        return jsonify({'error': 'product not found'}), 404

    if recent_attempts(db, 'review') >= MAX_REVIEWS_PER_WINDOW:
        db.commit()
        response = jsonify({'error': 'You have sent several reviews already. Please try again in a few minutes.'})
        response.headers['Retry-After'] = str(LIMIT_WINDOW_MINUTES * 60)
        return response, 429

    record_attempt(db, 'review')
    cursor = db.execute(
        'INSERT INTO feedback (product_id, rating, comment, reviewer_name) VALUES (?, ?, ?, ?)',
        (product_id, rating, comment, reviewer_name)
    )
    db.commit()

    return jsonify({'success': True, 'id': cursor.lastrowid}), 200


# ── Commands: flask add-product, remove-product, delete-review, backup ──────

@app.cli.command('add-product')
@click.argument('name')
@click.argument('category')
@click.argument('description')
def add_product(name, category, description):
    """Add a real product for people to review."""
    init_db()
    db = get_db()
    cursor = db.execute(
        'INSERT INTO products (name, category, description) VALUES (?, ?, ?)',
        (name, category, description)
    )
    db.commit()
    click.echo(f'Added "{name}" at /product/{cursor.lastrowid}')


@app.cli.command('remove-product')
@click.argument('product_id', type=int)
def remove_product(product_id):
    """Remove a product that has no reviews."""
    init_db()
    db = get_db()
    if db.execute('SELECT 1 FROM feedback WHERE product_id = ?', (product_id,)).fetchone():
        raise click.ClickException('That product has reviews, so it was not removed.')
    if db.execute('DELETE FROM products WHERE id = ?', (product_id,)).rowcount == 0:
        raise click.ClickException('No product has that number.')
    db.commit()
    click.echo(f'Removed product {product_id}')


@app.cli.command('delete-review')
@click.argument('review_id', type=int)
def delete_review(review_id):
    """Delete one review, for spam or when its author asks. The admin page shows its number."""
    init_db()
    db = get_db()
    if db.execute('DELETE FROM feedback WHERE id = ?', (review_id,)).rowcount == 0:
        raise click.ClickException('No review has that number.')
    db.commit()
    click.echo(f'Deleted review {review_id}')


@app.cli.command('backup')
@click.argument('path', type=click.Path(dir_okay=False))
def backup(path):
    """Save a copy of the database, safe to run while the site is live."""
    if os.path.exists(path):
        raise click.ClickException(f'{path} already exists. Choose a new name.')
    init_db()
    copy = sqlite3.connect(path)
    get_db().backup(copy)
    copy.close()
    click.echo(f'Saved a backup to {path}')


if __name__ == '__main__':
    init_db()
    app.run(debug=True)
