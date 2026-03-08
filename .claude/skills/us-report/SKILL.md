---
name: us-report
description: US 종목 종합 리포트를 생성합니다. 사용법 /us-report NVDA 또는 /us-report AAPL
---

US 종목 종합 리포트를 생성합니다. 아래 순서로 진행합니다:

## 1단계: 리포트 생성
Bash tool로 아래 명령을 실행합니다:
```bash
cd /Users/herald/Projects/stock_agent && uv run python -m stock_agent report-us "$TICKER"
```
- `$TICKER`에 사용자가 입력한 종목 심볼을 넣습니다 (대문자).

## 2단계: 결과 확인
- 실행 결과가 Markdown 리포트로 출력됩니다.
- 리포트는 `output/reports/us_{ticker}_{date}.md`에 자동 저장됩니다.

## 3단계: 핵심 요약
리포트의 핵심 내용을 2-3줄로 요약해서 제공합니다:
- 현재가, 전일대비, 시가총액
- 핵심 지표 (PER, EPS, Beta)
- 최근 분기 실적 트렌드
