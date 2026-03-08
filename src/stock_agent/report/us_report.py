"""US 종목 종합 리포트 생성"""
from datetime import date
from pathlib import Path

from stock_agent.config import REPORTS_DIR
from stock_agent.data.us_stock import collect_us_stock


def _fmt_large_num(n: float | None) -> str:
    """큰 수 포맷: 1.5T, 200B, 50M"""
    if n is None:
        return "N/A"
    abs_n = abs(n)
    sign = "-" if n < 0 else ""
    if abs_n >= 1e12:
        return f"{sign}{abs_n/1e12:.2f}T"
    elif abs_n >= 1e9:
        return f"{sign}{abs_n/1e9:.2f}B"
    elif abs_n >= 1e6:
        return f"{sign}{abs_n/1e6:.2f}M"
    else:
        return f"{sign}{abs_n:,.0f}"


def _fmt_pct(n: float | None) -> str:
    if n is None:
        return "N/A"
    return f"{n:+.2f}%"


def generate_us_report(ticker: str, save: bool = True) -> str:
    """US 종목 종합 Markdown 리포트 생성

    Args:
        ticker: 종목 심볼 (예: 'NVDA', 'AAPL')
        save: output/reports/에 파일 저장 여부
    Returns:
        Markdown 리포트 문자열
    """
    ticker = ticker.upper()

    # 데이터 수집
    data = collect_us_stock(ticker)
    info = data["info"]
    prices = data["prices"]
    stats = data["stats"]
    financials = data["financials"]

    name = info.get("name", ticker)
    today = date.today()

    # --- 리포트 빌드 ---
    lines = []
    lines.append(f"# 📊 {name} ({ticker}) 종합 리포트")
    lines.append(f"")
    lines.append(f"**생성일**: {today.isoformat()}")
    lines.append(f"**시장**: US ({info.get('sector', 'N/A')} / {info.get('industry', 'N/A')})")
    lines.append("")

    # 현재가 정보
    if prices:
        latest = prices[-1]
        prev = prices[-2] if len(prices) > 1 else latest
        change = latest["close"] - prev["close"]
        change_pct = (change / prev["close"] * 100) if prev["close"] else 0

        lines.append("## 현재가 정보")
        lines.append("")
        lines.append(f"| 항목 | 값 |")
        lines.append(f"|------|-----|")
        lines.append(f"| 현재가 | ${latest['close']:,.2f} |")
        lines.append(f"| 전일대비 | ${change:+,.2f} ({change_pct:+.2f}%) |")
        lines.append(f"| 거래량 | {latest['volume']:,.0f} |")
        lines.append(f"| 날짜 | {latest['date']} |")

        if stats.get("market_cap"):
            lines.append(f"| 시가총액 | {_fmt_large_num(stats['market_cap'])} |")
        lines.append("")

    # 핵심 지표
    lines.append("## 핵심 지표")
    lines.append("")
    lines.append(f"| 지표 | 값 |")
    lines.append(f"|------|-----|")
    lines.append(f"| PER (TTM) | {stats.get('pe_ratio', 'N/A')} |")
    lines.append(f"| Forward PE | {stats.get('forward_pe', 'N/A')} |")
    lines.append(f"| EPS (TTM) | ${stats.get('eps', 'N/A')} |")
    lines.append(f"| Forward EPS | ${stats.get('forward_eps', 'N/A')} |")
    lines.append(f"| Beta | {stats.get('beta', 'N/A')} |")
    if stats.get("dividend_yield"):
        lines.append(f"| 배당수익률 | {stats['dividend_yield']*100:.2f}% |")
    else:
        lines.append(f"| 배당수익률 | N/A |")
    lines.append("")

    # 52주 레인지
    w52_high = stats.get("52w_high")
    w52_low = stats.get("52w_low")
    if prices and w52_high and w52_low:
        current = prices[-1]["close"]
        from_high = (current - w52_high) / w52_high * 100
        from_low = (current - w52_low) / w52_low * 100

        lines.append("## 52주 레인지")
        lines.append("")
        lines.append(f"| 항목 | 값 |")
        lines.append(f"|------|-----|")
        lines.append(f"| 52주 최고 | ${w52_high:,.2f} ({from_high:+.1f}%) |")
        lines.append(f"| 52주 최저 | ${w52_low:,.2f} ({from_low:+.1f}%) |")
        lines.append("")

    # 이동평균선
    if prices and len(prices) >= 20:
        closes = [p["close"] for p in prices]
        ma5 = sum(closes[-5:]) / 5
        ma20 = sum(closes[-20:]) / 20
        ma50 = sum(closes[-50:]) / 50 if len(closes) >= 50 else None
        ma200 = sum(closes[-200:]) / 200 if len(closes) >= 200 else None

        lines.append("## 이동평균선")
        lines.append("")
        lines.append(f"| MA | 값 | 현재가 대비 |")
        lines.append(f"|------|-----|------|")
        current = closes[-1]
        lines.append(f"| MA5 | ${ma5:,.2f} | {_fmt_pct((current/ma5-1)*100)} |")
        lines.append(f"| MA20 | ${ma20:,.2f} | {_fmt_pct((current/ma20-1)*100)} |")
        if ma50:
            lines.append(f"| MA50 | ${ma50:,.2f} | {_fmt_pct((current/ma50-1)*100)} |")
        if ma200:
            lines.append(f"| MA200 | ${ma200:,.2f} | {_fmt_pct((current/ma200-1)*100)} |")
        lines.append("")

    # 분기 실적
    if financials:
        lines.append("## 분기별 실적")
        lines.append("")
        lines.append(f"| 분기 | Revenue | Operating Income | Net Income | OPM% |")
        lines.append(f"|------|---------|-----------------|------------|------|")
        # 최신 8분기
        sorted_fins = sorted(
            financials,
            key=lambda x: (x["fiscal_year"], x["fiscal_quarter"]),
            reverse=True,
        )
        for f in sorted_fins[:8]:
            q_label = f"FY{f['fiscal_year']}Q{f['fiscal_quarter']}"
            rev = _fmt_large_num(f.get("revenue"))
            op = _fmt_large_num(f.get("operating_profit"))
            ni = _fmt_large_num(f.get("net_income"))
            opm = f"{f['opm_pct']:.1f}%" if f.get("opm_pct") else "N/A"
            lines.append(f"| {q_label} | {rev} | {op} | {ni} | {opm} |")
        lines.append("")

    # 수익률
    if prices and len(prices) > 5:
        current = prices[-1]["close"]
        periods = {"1일": 1, "5일": 5, "1개월": 21, "3개월": 63, "6개월": 126, "1년": 252}
        lines.append("## 수익률")
        lines.append("")
        lines.append(f"| 기간 | 수익률 |")
        lines.append(f"|------|--------|")
        for label, days in periods.items():
            if len(prices) > days:
                past = prices[-(days + 1)]["close"]
                ret = (current - past) / past * 100
                lines.append(f"| {label} | {_fmt_pct(ret)} |")
        lines.append("")

    report = "\n".join(lines)

    # 저장
    if save:
        filepath = REPORTS_DIR / f"us_{ticker}_{today.isoformat()}.md"
        filepath.write_text(report, encoding="utf-8")

    return report
