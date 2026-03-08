"""KR 종목 종합 리포트 생성"""
from datetime import date, timedelta
from pathlib import Path

from stock_agent.config import REPORTS_DIR
from stock_agent.data.kr_stock import (
    collect_kr_stock,
    fetch_kr_fundamental,
    fetch_kr_investor_trading,
    get_ticker_by_name,
)


def generate_kr_report(ticker: str, save: bool = True) -> str:
    """KR 종목 종합 Markdown 리포트 생성

    Args:
        ticker: 종목코드 (예: '005930') 또는 종목명 (예: '삼성전자')
        save: output/reports/에 파일 저장 여부
    Returns:
        Markdown 리포트 문자열
    """
    # 종목명으로 입력된 경우 티커 변환
    if not ticker.isdigit():
        resolved = get_ticker_by_name(ticker)
        if not resolved:
            return f"❌ 종목을 찾을 수 없습니다: {ticker}"
        ticker = resolved

    # 데이터 수집
    data = collect_kr_stock(ticker, days=365)
    info = data["info"]
    prices = data["prices"]
    fundamentals = data["fundamentals"]
    market_cap = data["market_cap"]
    investor = data["investor_trading"]

    name = info["name"]
    today = date.today()

    # --- 리포트 빌드 ---
    lines = []
    lines.append(f"# 📊 {name} ({ticker}) 종합 리포트")
    lines.append(f"")
    lines.append(f"**생성일**: {today.isoformat()}")
    lines.append(f"**시장**: KRX")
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
        lines.append(f"| 현재가 | {latest['close']:,.0f}원 |")
        lines.append(f"| 전일대비 | {change:+,.0f}원 ({change_pct:+.2f}%) |")
        lines.append(f"| 거래량 | {latest['volume']:,.0f} |")
        lines.append(f"| 날짜 | {latest['date']} |")

        if market_cap:
            mc = market_cap["market_cap"]
            mc_trillion = mc / 1_000_000_000_000
            lines.append(f"| 시가총액 | {mc_trillion:,.1f}조원 |")
            lines.append(f"| 상장주식수 | {market_cap['shares_outstanding']:,} |")

        lines.append("")

    # PER/PBR/배당
    if fundamentals:
        f_latest = fundamentals[-1]
        lines.append("## 밸류에이션")
        lines.append("")
        lines.append(f"| 지표 | 값 |")
        lines.append(f"|------|-----|")
        lines.append(f"| PER | {f_latest['per']:.2f} |")
        lines.append(f"| PBR | {f_latest['pbr']:.2f} |")
        lines.append(f"| 배당수익률 | {f_latest['dividend_yield']:.2f}% |")
        lines.append("")

    # 52주 최고/최저
    if prices and len(prices) > 20:
        highs = [p["high"] for p in prices]
        lows = [p["low"] for p in prices]
        w52_high = max(highs)
        w52_low = min(lows)
        current = prices[-1]["close"]
        from_high = (current - w52_high) / w52_high * 100
        from_low = (current - w52_low) / w52_low * 100

        lines.append("## 52주 레인지")
        lines.append("")
        lines.append(f"| 항목 | 값 |")
        lines.append(f"|------|-----|")
        lines.append(f"| 52주 최고 | {w52_high:,.0f}원 ({from_high:+.1f}%) |")
        lines.append(f"| 52주 최저 | {w52_low:,.0f}원 ({from_low:+.1f}%) |")
        lines.append("")

    # 이동평균선
    if prices and len(prices) >= 20:
        closes = [p["close"] for p in prices]
        ma5 = sum(closes[-5:]) / 5
        ma20 = sum(closes[-20:]) / 20
        ma60 = sum(closes[-60:]) / 60 if len(closes) >= 60 else None
        ma120 = sum(closes[-120:]) / 120 if len(closes) >= 120 else None

        lines.append("## 이동평균선")
        lines.append("")
        lines.append(f"| MA | 값 | 현재가 대비 |")
        lines.append(f"|------|-----|------|")
        current = closes[-1]
        lines.append(f"| MA5 | {ma5:,.0f}원 | {(current/ma5-1)*100:+.2f}% |")
        lines.append(f"| MA20 | {ma20:,.0f}원 | {(current/ma20-1)*100:+.2f}% |")
        if ma60:
            lines.append(f"| MA60 | {ma60:,.0f}원 | {(current/ma60-1)*100:+.2f}% |")
        if ma120:
            lines.append(f"| MA120 | {ma120:,.0f}원 | {(current/ma120-1)*100:+.2f}% |")
        lines.append("")

    # 투자자별 매매동향 (최근 5일)
    if investor and len(investor) >= 5:
        lines.append("## 투자자별 순매수 (최근 5일)")
        lines.append("")
        lines.append(f"| 날짜 | 외국인 | 기관 | 개인 |")
        lines.append(f"|------|--------|------|------|")
        for row in investor[-5:]:
            lines.append(
                f"| {row['date']} "
                f"| {row['foreign']:+,.0f} "
                f"| {row['institution']:+,.0f} "
                f"| {row['individual']:+,.0f} |"
            )

        # 합계
        foreign_sum = sum(r["foreign"] for r in investor[-5:])
        inst_sum = sum(r["institution"] for r in investor[-5:])
        indiv_sum = sum(r["individual"] for r in investor[-5:])
        lines.append(
            f"| **합계** "
            f"| **{foreign_sum:+,.0f}** "
            f"| **{inst_sum:+,.0f}** "
            f"| **{indiv_sum:+,.0f}** |"
        )
        lines.append("")

    # 최근 수익률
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
                lines.append(f"| {label} | {ret:+.2f}% |")
        lines.append("")

    report = "\n".join(lines)

    # 저장
    if save:
        filepath = REPORTS_DIR / f"kr_{ticker}_{today.isoformat()}.md"
        filepath.write_text(report, encoding="utf-8")

    return report
