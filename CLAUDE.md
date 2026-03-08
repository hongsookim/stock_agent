# Stock Agent

## 역할
개인 주식 투자 분석 자동화 에이전트. KR/US 종목 리포트, 모닝 브리핑, 섹터 분석, 공시 모니터링을 수행합니다.

## 기술 스택
- Python 3.11+ / uv
- pykrx (KR 시세), yfinance (US 시세)
- OpenDartReader (KR 공시), edgartools (US 공시)
- SQLite + SQLAlchemy (데이터 저장)
- matplotlib + mplfinance (차트)
- typer + rich (CLI)

## 프로젝트 구조
```
src/stock_agent/
├── data/       # 데이터 수집 (kr_stock, us_stock, dart_api 등)
├── db/         # SQLite models + repository
├── analysis/   # 재무/기술 분석
├── report/     # 리포트 생성
├── chart/      # 차트 생성
├── notify/     # Slack 알림
├── config.py   # 설정 관리
└── cli.py      # typer CLI 진입점
```

## 핵심 명령어
```bash
# KR 종목 리포트
python -m stock_agent report-kr --ticker 005930

# US 종목 리포트
python -m stock_agent report-us --ticker NVDA

# 모닝 브리핑
python -m stock_agent morning
```

## 규칙
1. 리포트 출력은 한국어
2. 리포트 저장 경로: output/reports/
3. 차트 저장 경로: output/charts/
4. .env에 API 키 관리 (절대 커밋 금지)
