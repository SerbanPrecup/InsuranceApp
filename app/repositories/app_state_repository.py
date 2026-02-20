from sqlalchemy.orm import Session

from app.models import AppStateModel


class AppStateRepository:
    def __init__(self, session: Session):
        self.session = session

    def get(self, key: str) -> AppStateModel | None:
        return self.session.get(AppStateModel, key)

    def set(self, key: str, value: str) -> AppStateModel:
        item = self.get(key)
        if item is None:
            item = AppStateModel(key=key, value=value)
            self.session.add(item)
        else:
            item.value = value
        return item
