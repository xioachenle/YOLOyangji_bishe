"""Schema additions for local databases created by earlier releases.
Runs on every start; existing tables and rows are kept intact."""
from datetime import datetime
from sqlalchemy import func, inspect, text
from models import db, Account, Audit

ACCOUNT_COLUMNS = [
    ('platform', 'BOOLEAN NOT NULL DEFAULT 0'),
    ('disabled', 'BOOLEAN NOT NULL DEFAULT 0'),
    ('demo', 'BOOLEAN NOT NULL DEFAULT 0'),
    ('created', 'DATETIME'),
]


def upgrade_schema():
    insp = inspect(db.engine)
    names = {c['name'] for c in insp.get_columns('account')}
    for name, ddl in ACCOUNT_COLUMNS:
        if name not in names:
            db.session.execute(text(f'ALTER TABLE account ADD COLUMN {name} {ddl}'))
            db.session.commit()
    if 'notice' in set(insp.get_table_names()):
        cols = {c['name'] for c in insp.get_columns('notice')}
        for name, ddl in [('audience', "VARCHAR(16) NOT NULL DEFAULT 'all'"), ('user_id', 'INTEGER')]:
            if name not in cols:
                db.session.execute(text(f'ALTER TABLE notice ADD COLUMN {name} {ddl}'))
                db.session.commit()
    # Earlier accounts have no registration time. Use their earliest recorded
    # operation (usually the first login) and otherwise the upgrade time.
    for a in Account.query.filter(Account.created.is_(None)).all():
        first = db.session.query(func.min(Audit.at)).filter(Audit.owner == a.id).scalar()
        a.created = first or datetime.now()
    db.session.commit()
