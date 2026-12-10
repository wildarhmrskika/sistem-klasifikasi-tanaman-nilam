from database.db import db
from database.table.user import User


def get_all_users():
    return User.query.all()


def create_user(username: str, password: str) -> User:
    new_user = User(username=username, password=password)
    db.session.add(new_user)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return new_user

