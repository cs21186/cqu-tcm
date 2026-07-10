"""方剂组成管理 业务逻辑层"""

import logging
from sqlalchemy.orm import Session

from service.base import BaseService
from db.models.prescription_model import PrescriptionComposition

logger = logging.getLogger(__name__)


class PrescriptionCompositionService(BaseService):
    """方剂-药材组成 Service"""

    model = PrescriptionComposition

    def __init__(self, db: Session):
        super().__init__(db, PrescriptionComposition)

    def add_herb(self, data: dict) -> PrescriptionComposition:
        """添加一味药材到方剂"""
        existing = self.db.query(PrescriptionComposition).filter(
            PrescriptionComposition.prescription_id == data["prescription_id"],
            PrescriptionComposition.herb_id == data["herb_id"],
            PrescriptionComposition.is_deleted == False,
        ).first()
        if existing:
            raise ValueError(f"该药材已在此方剂中 (id={existing.id})")
        return self.create(data)

    def remove_herb(self, composition_id: int) -> bool:
        """从方剂中移除一味药材"""
        return self.soft_delete(composition_id)
