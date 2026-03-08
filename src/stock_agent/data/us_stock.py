"""US 주식 데이터 수집 - yfinance"""
from datetime import date, timedelta

import yfinance as yf

from stock_agent.db.repository import StockRepository


def fetch_us_company_info(ticker: str) -> dict:
    """US 종목 기본 정보 조회"""
    stock = yf.Ticker(ticker)
    info = stock.info or {}
    return {
        "ticker": ticker,
        "name": info.get("longName") or info.get("shortName") or ticker,
        "market": "US",
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "description": info.get("longBusinessSummary"),
    }


def fetch_us_prices(ticker: str, period: str = "1y") -> list[dict]:
    """US 일별 시세 조회 (yfinance)"""
    stock = yf.Ticker(ticker)
    df = stock.history(period=period)
    if df.empty:
        return []

    prices = []
    for idx, row in df.iterrows():
        prices.append({
            "date": idx.date() if hasattr(idx, "date") else idx,
            "open": float(row["Open"]),
            "high": float(row["High"]),
            "low": float(row["Low"]),
            "close": float(row["Close"]),
            "volume": float(row["Volume"]),
        })
    return prices


def fetch_us_key_stats(ticker: str) -> dict:
    """US 핵심 지표 (시총, PER, EPS, Beta 등)"""
    stock = yf.Ticker(ticker)
    info = stock.info or {}
    return {
        "market_cap": info.get("marketCap"),
        "pe_ratio": info.get("trailingPE"),
        "forward_pe": info.get("forwardPE"),
        "eps": info.get("trailingEps"),
        "forward_eps": info.get("forwardEps"),
        "beta": info.get("beta"),
        "dividend_yield": info.get("dividendYield"),
        "52w_high": info.get("fiftyTwoWeekHigh"),
        "52w_low": info.get("fiftyTwoWeekLow"),
        "avg_volume": info.get("averageVolume"),
        "shares_outstanding": info.get("sharesOutstanding"),
    }


def fetch_us_financials(ticker: str) -> list[dict]:
    """US 분기별 실적 (yfinance)"""
    stock = yf.Ticker(ticker)
    results = []

    # Quarterly Income Statement
    q_income = stock.quarterly_income_stmt
    if q_income is not None and not q_income.empty:
        for col in q_income.columns:
            q_date = col.date() if hasattr(col, "date") else col
            # 분기 추정: 월 기준
            month = q_date.month if hasattr(q_date, "month") else 1
            quarter = (month - 1) // 3 + 1

            revenue = _safe_float(q_income, "Total Revenue", col)
            op = _safe_float(q_income, "Operating Income", col)
            ni = _safe_float(q_income, "Net Income", col)
            eps = _safe_float(q_income, "Basic EPS", col)
            opm = (op / revenue * 100) if revenue and op else None

            results.append({
                "fiscal_year": q_date.year if hasattr(q_date, "year") else 2024,
                "fiscal_quarter": quarter,
                "revenue": revenue,
                "operating_profit": op,
                "net_income": ni,
                "opm_pct": opm,
                "eps": eps,
                "source": "yfinance",
            })

    return results


def _safe_float(df, label: str, col) -> float | None:
    """DataFrame에서 안전하게 float 추출"""
    try:
        if label in df.index:
            val = df.loc[label, col]
            if val is not None and str(val) != "nan":
                return float(val)
    except (KeyError, TypeError, ValueError):
        pass
    return None


def collect_us_stock(ticker: str, period: str = "1y") -> dict:
    """US 종목 데이터 전체 수집 + DB 저장"""
    repo = StockRepository()
    try:
        # 기본 정보
        info = fetch_us_company_info(ticker)
        repo.upsert_company(**{k: v for k, v in info.items() if k != "description" or v})

        # 시세
        prices = fetch_us_prices(ticker, period)
        if prices:
            repo.upsert_daily_prices(ticker, prices)

        # 핵심 지표
        stats = fetch_us_key_stats(ticker)

        # 분기 실적
        financials = fetch_us_financials(ticker)
        for f in financials:
            repo.upsert_quarterly_financial(ticker, f)

        return {
            "info": info,
            "prices": prices,
            "stats": stats,
            "financials": financials,
        }
    finally:
        repo.close()
