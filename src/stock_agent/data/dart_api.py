"""DART 공시 데이터 수집 - OpenDartReader"""
from datetime import date, timedelta

from stock_agent.config import DART_API_KEY
from stock_agent.db.repository import StockRepository


def _get_dart():
    """OpenDartReader 인스턴스 (lazy import)"""
    try:
        import OpenDartReader
    except ImportError:
        raise ImportError("opendartreader 패키지가 필요합니다: uv add opendartreader")

    if not DART_API_KEY:
        raise ValueError("DART_API_KEY가 설정되지 않았습니다. .env 파일을 확인하세요.")

    return OpenDartReader(DART_API_KEY)


def fetch_dart_financials(ticker: str, year: int | None = None) -> list[dict]:
    """DART 실적 조회 (최근 분기)"""
    dart = _get_dart()
    if year is None:
        year = date.today().year

    results = []
    for reprt_code in ["11013", "11012", "11014", "11011"]:  # 1Q, 반기, 3Q, 연간
        quarter_map = {"11013": 1, "11012": 2, "11014": 3, "11011": 4}
        try:
            df = dart.finstate(ticker, year, reprt_code=reprt_code)
            if df is None or df.empty:
                continue

            revenue_row = df[df["account_nm"].str.contains("매출액|영업수익", na=False)]
            op_row = df[df["account_nm"].str.contains("영업이익", na=False)]
            ni_row = df[df["account_nm"].str.contains("당기순이익", na=False)]

            revenue = _parse_amount(revenue_row)
            op = _parse_amount(op_row)
            ni = _parse_amount(ni_row)
            opm = (op / revenue * 100) if revenue and op else None

            results.append({
                "fiscal_year": year,
                "fiscal_quarter": quarter_map[reprt_code],
                "revenue": revenue,
                "operating_profit": op,
                "net_income": ni,
                "opm_pct": opm,
                "source": "dart",
            })
        except Exception:
            continue

    return results


def _parse_amount(df_rows) -> float | None:
    """DART 금액 파싱 (문자열 → float)"""
    if df_rows is None or df_rows.empty:
        return None
    try:
        val = df_rows.iloc[0].get("thstrm_amount", "")
        if isinstance(val, str):
            val = val.replace(",", "").replace(" ", "")
        return float(val) if val else None
    except (ValueError, TypeError, IndexError):
        return None


def fetch_dart_disclosures(
    ticker: str, days: int = 30, keyword: str | None = None
) -> list[dict]:
    """DART 공시 목록 조회"""
    dart = _get_dart()
    end = date.today()
    start = end - timedelta(days=days)

    try:
        df = dart.list(
            ticker,
            start=start.strftime("%Y-%m-%d"),
            end=end.strftime("%Y-%m-%d"),
            kind="",  # 전체
        )
        if df is None or df.empty:
            return []

        results = []
        for _, row in df.iterrows():
            title = str(row.get("report_nm", ""))
            if keyword and keyword not in title:
                continue
            results.append({
                "date": _parse_date(row.get("rcept_dt", "")),
                "title": title,
                "type": str(row.get("pblntf_ty", "")),
                "url": f"https://dart.fss.or.kr/dsaf001/main.do?rcpNo={row.get('rcept_no', '')}",
                "source": "dart",
            })
        return results
    except Exception:
        return []


def _parse_date(date_str: str) -> date:
    """DART 날짜 파싱"""
    date_str = str(date_str).replace("-", "").replace(".", "").strip()[:8]
    if len(date_str) == 8:
        return date(int(date_str[:4]), int(date_str[4:6]), int(date_str[6:8]))
    return date.today()


def collect_dart_data(ticker: str) -> dict:
    """DART 데이터 전체 수집 + DB 저장"""
    repo = StockRepository()
    try:
        # 실적
        current_year = date.today().year
        financials = []
        for year in [current_year - 1, current_year]:
            financials.extend(fetch_dart_financials(ticker, year))

        for f in financials:
            repo.upsert_quarterly_financial(ticker, f)

        # 공시
        disclosures = fetch_dart_disclosures(ticker, days=30)
        for d in disclosures:
            repo.add_disclosure(ticker, d)

        return {
            "financials": financials,
            "disclosures": disclosures,
        }
    finally:
        repo.close()
