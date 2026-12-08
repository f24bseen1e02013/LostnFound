import math

from sqlalchemy import func, select


def paginate(db, stmt, page: int, page_size: int):
    """Count the matches, then fetch one page. Returns (rows, total, pages). NFR-P04."""
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.scalars(stmt.offset((page - 1) * page_size).limit(page_size)).unique().all()
    return rows, total, (math.ceil(total / page_size) if total else 0)
