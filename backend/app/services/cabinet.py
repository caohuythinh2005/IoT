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
    # The clients take the limit from here instead of declaring their own.
    max_compartments: int = Field(default_factory=lambda: settings.TOTAL_SLOTS)
    updated_at: Optional[str] = None
    updated_by: Optional[str] = None


def default_layout() -> CabinetLayout:
    """A grid with one cell per configured compartment, control column on the right. One and four
    compartments are the cabinets built in hardware/variants."""
    count = settings.TOTAL_SLOTS
    columns = 1 if count == 1 else 2
    if count == 1:
        variant, size = "demo-mini-1-ngan", {"width_mm": 195, "height_mm": 390, "depth_mm": 390}
    else:
        variant = "tu-4-ngan" if count == 4 else "custom"
        size = {"width_mm": 195, "height_mm": 362.5, "depth_mm": 385}
    name = "Tủ demo 1 ngăn" if count == 1 else f"Tủ {count} ngăn"
    return CabinetLayout(name=name, variant=variant, rows=(count + columns - 1) // columns, columns=columns,
                         control_column="right",
                         compartments=[Compartment(slot_id=i + 1, row=i // columns, col=i % columns, **size)
                                       for i in range(count)])


def load(db: Session) -> CabinetResponse:
    row = db.get(CabinetConfig, 1)
    saved = json.loads(row.layout) if row else None
    # A layout saved for more compartments than are now configured no longer applies.
    if not saved or any(c["slot_id"] > settings.TOTAL_SLOTS for c in saved["compartments"]):
        return CabinetResponse(**default_layout().model_dump())
    return CabinetResponse(**saved,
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
