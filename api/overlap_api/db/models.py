"""Database models (brief §5). M1 adds the fund tables; holdings tables arrive in M2.

Works on SQLite (local development) and PostgreSQL (CI and production).
"""

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _enum(cls: type[StrEnum], length: int) -> Enum:
    """Store enum values (\"direct\"), not member names (\"DIRECT\")."""
    return Enum(
        cls,
        native_enum=False,
        length=length,
        values_callable=lambda e: [m.value for m in e],
    )


class Base(DeclarativeBase):
    pass


class PlanType(StrEnum):
    DIRECT = "direct"
    REGULAR = "regular"


class OptionType(StrEnum):
    GROWTH = "growth"
    IDCW = "idcw"


class AssetClass(StrEnum):
    """Coarse grouping of SEBI categories, used for search filters."""

    EQUITY = "equity"
    HYBRID = "hybrid"
    DEBT = "debt"
    INDEX_EQUITY = "index_equity"
    ETF_EQUITY = "etf_equity"
    SOLUTION = "solution"  # retirement, children's, life cycle
    FOF = "fof"
    OTHER = "other"


class Amc(Base):
    __tablename__ = "amc"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)
    slug: Mapped[str] = mapped_column(String(200), unique=True)

    schemes: Mapped[list["Scheme"]] = relationship(back_populates="amc")


class Scheme(Base):
    """A parent scheme. All its plans and options share one portfolio."""

    __tablename__ = "scheme"
    __table_args__ = (UniqueConstraint("amc_id", "name_key"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    amc_id: Mapped[int] = mapped_column(ForeignKey("amc.id"))
    name: Mapped[str] = mapped_column(String(300))
    # Normalised name used to group plans; unique within an AMC.
    name_key: Mapped[str] = mapped_column(String(300))
    slug: Mapped[str] = mapped_column(String(320), unique=True)
    # SEBI category exactly as the source writes it, split at the first " - ".
    category: Mapped[str | None] = mapped_column(String(200))
    sub_category: Mapped[str | None] = mapped_column(String(200))
    scheme_type: Mapped[str | None] = mapped_column(String(100))  # e.g. "Open Ended Schemes"
    asset_class: Mapped[AssetClass] = mapped_column(_enum(AssetClass, 20), default=AssetClass.OTHER)
    benchmark: Mapped[str | None] = mapped_column(String(300))
    is_equity_oriented: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    amc: Mapped[Amc] = relationship(back_populates="schemes")
    plans: Mapped[list["SchemePlan"]] = relationship(back_populates="scheme")


class SchemePlan(Base):
    """One plan/option of a scheme, identified by its AMFI scheme code."""

    __tablename__ = "scheme_plan"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    scheme_id: Mapped[int | None] = mapped_column(ForeignKey("scheme.id"), index=True)
    amfi_code: Mapped[int] = mapped_column(Integer, unique=True)
    name_raw: Mapped[str] = mapped_column(String(400))
    isin_growth: Mapped[str | None] = mapped_column(String(12))
    isin_idcw: Mapped[str | None] = mapped_column(String(12))
    plan: Mapped[PlanType | None] = mapped_column(_enum(PlanType, 10))
    option: Mapped[OptionType | None] = mapped_column(_enum(OptionType, 10))
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)
    last_nav_date: Mapped[date | None] = mapped_column(Date)
    # When fund house / category were last read from the source.
    meta_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Set when the plan could not be mapped to a parent scheme; listed in the review report.
    mapping_issue: Mapped[str | None] = mapped_column(Text)

    scheme: Mapped[Scheme | None] = relationship(back_populates="plans")


class Nav(Base):
    __tablename__ = "nav"

    scheme_plan_id: Mapped[int] = mapped_column(ForeignKey("scheme_plan.id"), primary_key=True)
    date: Mapped[date] = mapped_column(Date, primary_key=True)
    nav: Mapped[Decimal] = mapped_column(Numeric(18, 5))
    source: Mapped[str] = mapped_column(String(40), default="mfapi.in")
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class DataRefresh(Base):
    """One run of a data job: what was fetched, from where, and how it went."""

    __tablename__ = "data_refresh"
    __table_args__ = (Index("ix_data_refresh_kind_started", "kind", "started_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[str] = mapped_column(String(40))  # e.g. "scheme_master"
    source: Mapped[str] = mapped_column(String(200))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20))  # running | ok | failed | rejected
    items: Mapped[int | None] = mapped_column(Integer)
    notes: Mapped[str | None] = mapped_column(Text)
