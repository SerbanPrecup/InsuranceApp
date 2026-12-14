from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

def paginate(
    session: Session, stmt: Select, *, limit: int, offset: int
) -> tuple[list, int]:
    """Run `stmt` for one page and return (items, total row count)."""
    total = session.execute(
        select(func.count()).select_from(stmt.order_by(None).subquery())
    ).scalar_one()
    items = session.execute(stmt.limit(limit).offset(offset)).scalars().all()
    return list(items), int(total)
