"""SQLAlchemy 테이블 정의"""
from datetime import date, datetime

from sqlalchemy import (
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from stock_agent.config import DATABASE_URL


class Base(DeclarativeBase):
    pass


class Company(Base):
    """종목 마스터"""
    __tablename__ = "companies"

    ticker = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    market = Column(String, nullable=False)  # KR, US
    sector = Column(String)
    industry = Column(String)
    wics_sector = Column(String)  # KR WICS 업종 분류
    description = Column(Text)


class QuarterlyFinancial(Base):
    """분기별 실적"""
    __tablename__ = "quarterly_financials"
    __table_args__ = (
        UniqueConstraint("ticker", "fiscal_year", "fiscal_quarter", "source"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String, ForeignKey("companies.ticker"), nullable=False)
    fiscal_year = Column(Integer, nullable=False)
    fiscal_quarter = Column(Integer, nullable=False)  # 1, 2, 3, 4
    revenue = Column(Float)           # 매출액
    operating_profit = Column(Float)  # 영업이익
    net_income = Column(Float)        # 순이익
    opm_pct = Column(Float)           # 영업이익률 (%)
    eps = Column(Float)               # 주당순이익
    eps_estimate = Column(Float)      # EPS 컨센서스
    source = Column(String)           # dart, yfinance, macrotrends


class DailyPrice(Base):
    """일별 시세"""
    __tablename__ = "daily_prices"
    __table_args__ = (
        UniqueConstraint("ticker", "date"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String, ForeignKey("companies.ticker"), nullable=False)
    date = Column(Date, nullable=False)
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    volume = Column(Float)


class Disclosure(Base):
    """공시 정보"""
    __tablename__ = "disclosures"
    __table_args__ = (
        UniqueConstraint("ticker", "date", "title", "source"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String, ForeignKey("companies.ticker"), nullable=False)
    date = Column(Date, nullable=False)
    title = Column(String, nullable=False)
    type = Column(String)       # 실적, 지분변동, 임원변동 등
    url = Column(String)
    source = Column(String)     # dart, sec_edgar
    summary = Column(Text)


class SectorGroup(Base):
    """섹터 그룹"""
    __tablename__ = "sector_groups"

    id = Column(Integer, primary_key=True, autoincrement=True)
    group_name = Column(String, nullable=False)
    market = Column(String, nullable=False)  # KR, US
    display_order = Column(Integer, default=0)


class SectorTicker(Base):
    """섹터-종목 매핑"""
    __tablename__ = "sector_tickers"
    __table_args__ = (
        UniqueConstraint("group_id", "ticker"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    group_id = Column(Integer, ForeignKey("sector_groups.id"), nullable=False)
    ticker = Column(String, ForeignKey("companies.ticker"), nullable=False)


# Engine & Session
engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(bind=engine)


def init_db():
    """DB 테이블 생성"""
    Base.metadata.create_all(engine)


def get_session() -> Session:
    """새 세션 반환"""
    return SessionLocal()
