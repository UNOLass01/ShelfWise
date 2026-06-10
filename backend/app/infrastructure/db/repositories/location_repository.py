from sqlalchemy.orm import Session

from app.domain.entities.location import Location
from app.infrastructure.db.models import LocationModel


class LocationRepository:
    def __init__(self, db: Session):
        self.db = db

    def _to_entity(self, model: LocationModel) -> Location:
        """ORM model -> domain entity (infrastructure -> domain)"""
        return Location(
            id=model.id,
            code=model.code,
            aisle=model.aisle,
            shelf=model.shelf,
            bin=model.bin,
            description=model.description or "",
        )

    def _to_model(self, entity: Location) -> LocationModel:
        """Domain entity -> ORM model (domain -> infrastructure)"""
        return LocationModel(
            code=entity.code,
            aisle=entity.aisle,
            shelf=entity.shelf,
            bin=entity.bin,
            description=entity.description,
        )

    def get_by_id(self, location_id: int) -> Location | None:
        model = self.db.query(LocationModel).filter_by(id=location_id).first()
        return self._to_entity(model) if model else None

    def get_by_code(self, code: str) -> Location | None:
        model = self.db.query(LocationModel).filter_by(code=code).first()
        return self._to_entity(model) if model else None

    def list_all(self) -> list[Location]:
        return [self._to_entity(model) for model in self.db.query(LocationModel).all()]

    def save(self, location: Location) -> Location:
        if location.id is None:
            model = self._to_model(location)
            self.db.add(model)
            self.db.commit()
            self.db.refresh(model)
            return self._to_entity(model)

        model = self.db.query(LocationModel).filter_by(id=location.id).first()
        model.code = location.code
        model.aisle = location.aisle
        model.shelf = location.shelf
        model.bin = location.bin
        model.description = location.description
        self.db.commit()
        return self._to_entity(model)

    def delete(self, location_id: int) -> bool:
        model = self.db.query(LocationModel).filter_by(id=location_id).first()
        if not model:
            return False
        self.db.delete(model)
        self.db.commit()
        return True