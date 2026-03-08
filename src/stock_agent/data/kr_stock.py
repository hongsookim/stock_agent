"""KR 주식 데이터 수집 - pykrx + 네이버 금융"""
from datetime import date, timedelta

from pykrx import stock as krx

from stock_agent.db.repository import StockRepository


def get_ticker_by_name(name: str) -> str | None:
    """종목명으로 티커 검색. 예: '삼성전자' -> '005930'"""
    today = date.today().strftime("%Y%m%d")
    tickers = krx.get_market_ticker_list(today, market="ALL")
    for t in tickers:
        if krx.get_market_ticker_name(t) == name:
            return t
    return None


def fetch_kr_company_info(ticker: str) -> dict:
    """KR 종목 기본 정보 조회"""
    today = date.today().strftime("%Y%m%d")
    name = krx.get_market_ticker_name(ticker)
    return {
        "ticker": ticker,
        "name": name,
        "market": "KR",
    }


def fetch_kr_prices(ticker: str, days: int = 365) -> list[dict]:
    """KR 일별 시세 조회 (pykrx)"""
    end = date.today()
    start = end - timedelta(days=days)
    df = krx.get_market_ohlcv(
        start.strftime("%Y%m%d"),
        end.strftime("%Y%m%d"),
        ticker,
    )
    if df.empty:
        return []

    prices = []
    for idx, row in df.iterrows():
        prices.append({
            "date": idx.date() if hasattr(idx, "date") else idx,
            "open": float(row["시가"]),
            "high": float(row["고가"]),
            "low": float(row["저가"]),
            "close": float(row["종가"]),
            "volume": float(row["거래량"]),
        })
    return prices


def fetch_kr_fundamental(ticker: str, days: int = 365) -> list[dict]:
    """KR PER/PBR/배당수익률 조회"""
    end = date.today()
    start = end - timedelta(days=days)
    df = krx.get_market_fundamental(
        start.strftime("%Y%m%d"),
        end.strftime("%Y%m%d"),
        ticker,
    )
    if df.empty:
        return []

    result = []
    for idx, row in df.iterrows():
        result.append({
            "date": idx.date() if hasattr(idx, "date") else idx,
            "per": float(row.get("PER", 0)),
            "pbr": float(row.get("PBR", 0)),
            "dividend_yield": float(row.get("DIV", 0)),
        })
    return result


def fetch_kr_investor_trading(ticker: str, days: int = 60) -> list[dict]:
    """외인/기관 순매수 조회"""
    end = date.today()
    start = end - timedelta(days=days)
    df = krx.get_market_trading_value_by_date(
        start.strftime("%Y%m%d"),
        end.strftime("%Y%m%d"),
        ticker,
    )
    if df.empty:
        return []

    result = []
    for idx, row in df.iterrows():
        result.append({
            "date": idx.date() if hasattr(idx, "date") else idx,
            "institution": float(row.get("기관합계", 0)),
            "foreign": float(row.get("외국인합계", 0)),
            "individual": float(row.get("개인", 0)),
        })
    return result


def fetch_kr_market_cap(ticker: str) -> dict | None:
    """시가총액 조회"""
    today = date.today().strftime("%Y%m%d")
    df = krx.get_market_cap(today, today, ticker)
    if df.empty:
        return None
    row = df.iloc[-1]
    return {
        "market_cap": int(row["시가총액"]),
        "shares_outstanding": int(row["상장주식수"]),
    }


def collect_kr_stock(ticker: str, days: int = 365) -> dict:
    """KR 종목 데이터 전체 수집 + DB 저장"""
    repo = StockRepository()
    try:
        # 기본 정보
        info = fetch_kr_company_info(ticker)
        repo.upsert_company(**info)

        # 시세
        prices = fetch_kr_prices(ticker, days)
        if prices:
            repo.upsert_daily_prices(ticker, prices)

        # 기본 지표
        fundamentals = fetch_kr_fundamental(ticker, days=30)

        # 시가총액
        market_cap = fetch_kr_market_cap(ticker)

        # 투자자별 매매동향
        investor = fetch_kr_investor_trading(ticker, days=60)

        return {
            "info": info,
            "prices": prices,
            "fundamentals": fundamentals,
            "market_cap": market_cap,
            "investor_trading": investor,
        }
    finally:
        repo.close()
