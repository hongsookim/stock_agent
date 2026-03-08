"""설정 관리 - .env 로딩 및 경로 관리"""
import os
from pathlib import Path

from dotenv import load_dotenv

# 프로젝트 루트
PROJECT_ROOT = Path(__file__).parent.parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# API Keys
DART_API_KEY = os.getenv("DART_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
GOOGLE_AI_API_KEY = os.getenv("GOOGLE_AI_API_KEY", "")
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "")

# DB
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{PROJECT_ROOT / 'data' / 'stock_agent.db'}")

# 출력 경로
OUTPUT_DIR = PROJECT_ROOT / "output"
REPORTS_DIR = OUTPUT_DIR / "reports"
CHARTS_DIR = OUTPUT_DIR / "charts"
EXCEL_DIR = OUTPUT_DIR / "excel"
BRIEFINGS_DIR = OUTPUT_DIR / "briefings"

# 출력 디렉토리 생성
for d in [REPORTS_DIR, CHARTS_DIR, EXCEL_DIR, BRIEFINGS_DIR]:
    d.mkdir(parents=True, exist_ok=True)
