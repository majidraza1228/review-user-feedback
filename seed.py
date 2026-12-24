#!/usr/bin/env python3
"""
Fill the local database with sample products and reviews.
Run: python seed.py

Every row is marked as sample data. A hosted site never shows it.
"""

from app import app, get_db, init_db
from sample_data import FEEDBACK, PRODUCTS


def seed():
    init_db()
    with app.app_context():
        db = get_db()
        count = db.execute('SELECT COUNT(*) FROM products').fetchone()[0]
        if count > 0:
            print(f'Database already has {count} products. Skipping seed.')
            print('To start again: delete database.db, then run python seed.py')
            return

        db.executemany(
            'INSERT INTO products (id, name, category, description, is_sample) VALUES (?, ?, ?, ?, 1)',
            PRODUCTS
        )
        db.executemany(
            'INSERT INTO feedback (product_id, rating, comment, reviewer_name, is_sample) VALUES (?, ?, ?, ?, 1)',
            FEEDBACK
        )
        db.commit()

    print(f'Added {len(PRODUCTS)} sample products and {len(FEEDBACK)} sample reviews.')
    print('Run python app.py and visit http://localhost:5000 to see them.')


if __name__ == '__main__':
    seed()
