"""Cabinet layout: where each compartment sits and its inner size, used by the UI and for sizing."""
import json
from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import CabinetConfig


class Compartment(BaseModel):
    slot_id: int = Field(ge=1, description="Compartment number used by the device (locker id)")
    row: int = Field(ge=0, description="Top row is 0")
    col: int = Field(ge=0, description="Left column is 0")
    row_span: int = Field(default=1, ge=1)
    col_span: int = Field(default=1, ge=1)
    width_mm: float = Field(gt=0, le=5000)
    height_mm: float = Field(gt=0, le=5000)
    depth_mm: float = Field(gt=0, le=5000)


class CabinetLayout(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    variant: str = Field(default="custom", max_length=40)
    rows: int = Field(ge=1, le=12)
    columns: int = Field(ge=1, le=12)
    control_column: Literal["left", "right", "none"] = "right"
    compartments: list[Compartment] = Field(min_length=1)

    @model_validator(mode="after")
    def check_grid(self) -> "CabinetLayout":
        ids = [c.slot_id for c in self.compartments]
        if len(ids) != len(set(ids)):
            raise ValueError("Each compartment number may appear only once")
        if max(ids) > settings.TOTAL_SLOTS:
            raise ValueError(f"The device supports compartments 1..{settings.TOTAL_SLOTS}")
        taken: set[tuple[int, int]] = set()
        for c in self.compartments:
            if c.row + c.row_span > self.rows or c.col + c.col_span > self.columns:
                raise ValueError(f"Compartment {c.slot_id} lies outside the {self.rows}x{self.columns} grid")
            cells = {(r, k) for r in range(c.row, c.row + c.row_span)
                     for k in range(c.col, c.col + c.col_span)}
            if cells & taken:
                raise ValueError(f"Compartment {c.slot_id} overlaps another compartment")
            taken |= cells
        return self


class CabinetResponse(CabinetLayout):
    updated_at: Optional[str] = None
    updated_by: Optional[str] = None


def default_layout() -> CabinetLayout:
    """The 4-compartment cabinet in hardware/variants/tu-4-ngan (2x2, control column on the right)."""
    size = {"width_mm": 195, "height_mm": 362.5, "depth_mm": 385}
    return CabinetLayout(name="Tủ 4 ngăn", variant="tu-4-ngan", rows=2, columns=2, control_column="right",
                         compartments=[Compartment(slot_id=i + 1, row=i // 2, col=i % 2, **size)
                                       for i in range(4)])


def load(db: Session) -> CabinetResponse:
    row = db.get(CabinetConfig, 1)
    if not row:
        return CabinetResponse(**default_layout().model_dump())
    return CabinetResponse(**json.loads(row.layout),
                           updated_at=row.updated_at.isoformat() if row.updated_at else None,
                           updated_by=row.updated_by)


def save(db: Session, layout: CabinetLayout, username: str) -> CabinetResponse:
    row = db.get(CabinetConfig, 1) or CabinetConfig(id=1)
    row.layout = layout.model_dump_json()
    row.updated_by = username
    row.updated_at = datetime.now(timezone.utc)
    db.merge(row)
    db.commit()
    return load(db)


def slot_ids(db: Session) -> list[int]:
    """Configured compartments, in the order automatic allocation should try them."""
    return sorted(c.slot_id for c in load(db).compartments)
