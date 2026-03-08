"""DB CRUD 인터페이스"""
from datetime import date, timedelta

from sqlalchemy import and_, desc
from sqlalchemy.orm import Session

from stock_agent.db.models import (
    Company,
    DailyPrice,
    Disclosure,
    QuarterlyFinancial,
    get_session,
    init_db,
)


class StockRepository:
    """주식 데이터 CRUD"""

    def __init__(self, session: Session | None = None):
        init_db()
        self.session = session or get_session()

    def close(self):
        self.session.close()

    # --- Company ---
    def upsert_company(self, ticker: str, name: str, market: str, **kwargs) -> Company:
        company = self.session.get(Company, ticker)
        if company:
            company.name = name
            company.market = market
            for k, v in kwargs.items():
                if hasattr(company, k):
                    setattr(company, k, v)
        else:
            company = Company(ticker=ticker, name=name, market=market, **kwargs)
            self.session.add(company)
        self.session.commit()
        return company

    def get_company(self, ticker: str) -> Company | None:
        return self.session.get(Company, ticker)

    # --- Daily Prices ---
    def upsert_daily_prices(self, ticker: str, prices: list[dict]):
        """가격 데이터 일괄 upsert. prices: [{date, open, high, low, close, volume}, ...]"""
        for p in prices:
            existing = (
                self.session.query(DailyPrice)
                .filter(and_(DailyPrice.ticker == ticker, DailyPrice.date == p["date"]))
                .first()
            )
            if existing:
                for k, v in p.items():
                    if k != "date" and hasattr(existing, k):
                        setattr(existing, k, v)
            else:
                self.session.add(DailyPrice(ticker=ticker, **p))
        self.session.commit()

    def get_daily_prices(
        self, ticker: str, start: date | None = None, end: date | None = None
    ) -> list[DailyPrice]:
        q = self.session.query(DailyPrice).filter(DailyPrice.ticker == ticker)
        if start:
            q = q.filter(DailyPrice.date >= start)
        if end:
            q = q.filter(DailyPrice.date <= end)
        return q.order_by(DailyPrice.date).all()

    def get_latest_price(self, ticker: str) -> DailyPrice | None:
        return (
            self.session.query(DailyPrice)
            .filter(DailyPrice.ticker == ticker)
            .order_by(desc(DailyPrice.date))
            .first()
        )

    # --- Quarterly Financials ---
    def upsert_quarterly_financial(self, ticker: str, data: dict):
        """분기 실적 upsert. data: {fiscal_year, fiscal_quarter, revenue, ...}"""
        existing = (
            self.session.query(QuarterlyFinancial)
            .filter(
                and_(
                    QuarterlyFinancial.ticker == ticker,
                    QuarterlyFinancial.fiscal_year == data["fiscal_year"],
                    QuarterlyFinancial.fiscal_quarter == data["fiscal_quarter"],
                    QuarterlyFinancial.source == data.get("source", ""),
                )
            )
            .first()
        )
        if existing:
            for k, v in data.items():
                if hasattr(existing, k):
                    setattr(existing, k, v)
        else:
            self.session.add(QuarterlyFinancial(ticker=ticker, **data))
        self.session.commit()

    def get_quarterly_financials(
        self, ticker: str, limit: int = 8
    ) -> list[QuarterlyFinancial]:
        return (
            self.session.query(QuarterlyFinancial)
            .filter(QuarterlyFinancial.ticker == ticker)
            .order_by(
                desc(QuarterlyFinancial.fiscal_year),
                desc(QuarterlyFinancial.fiscal_quarter),
            )
            .limit(limit)
            .all()
        )

    # --- Disclosures ---
    def add_disclosure(self, ticker: str, data: dict):
        existing = (
            self.session.query(Disclosure)
            .filter(
                and_(
                    Disclosure.ticker == ticker,
                    Disclosure.date == data["date"],
                    Disclosure.title == data["title"],
                    Disclosure.source == data.get("source", ""),
                )
            )
            .first()
        )
        if not existing:
            self.session.add(Disclosure(ticker=ticker, **data))
            self.session.commit()

    def get_recent_disclosures(
        self, ticker: str, days: int = 30
    ) -> list[Disclosure]:
        cutoff = date.today() - timedelta(days=days)
        return (
            self.session.query(Disclosure)
            .filter(and_(Disclosure.ticker == ticker, Disclosure.date >= cutoff))
            .order_by(desc(Disclosure.date))
            .all()
        )
