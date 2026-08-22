import os
from typing import List

def load_env():
    # Find .env file in the root directory (one level up from config/)
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env_path = os.path.join(base_dir, ".env")
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, val = line.split("=", 1)
                    key = key.strip()
                    val = val.strip()
                    # Strip double quotes or single quotes from value if present
                    if val.startswith('"') and val.endswith('"'):
                        val = val[1:-1]
                    elif val.startswith("'") and val.endswith("'"):
                        val = val[1:-1]
                    # Only set if not already set in environment to let system env take priority
                    if key not in os.environ:
                        os.environ[key] = val

# Load environment variables from .env file
load_env()

class Settings:
    def __init__(self):
        self.ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
        self.LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
        
        # Telegram settings
        self.TELEGRAM_BOT_TOKEN: str = os.getenv(
            "TELEGRAM_BOT_TOKEN", 
            "123456789:PlaceholderTokenForSkillStarBot"
        )
        self.TELEGRAM_PROXY: str | None = os.getenv("TELEGRAM_PROXY", None)
        
        # Database settings
        self.DATABASE_URL: str = os.getenv(
            "DATABASE_URL", 
            "postgresql+asyncpg://postgres:postgres@localhost:5432/skillstar"
        )
        
        raw_ids = os.getenv("ADMIN_TELEGRAM_IDS", "")
        self.ADMIN_TELEGRAM_IDS: List[int] = [
            int(x.strip()) for x in raw_ids.split(",") if x.strip().isdigit()
        ]
        
        # Minimum Deposit Configuration
        self.MIN_DEPOSIT_UZS: int = int(os.getenv("MIN_DEPOSIT_UZS", "10000"))
        
        # Payment Instructions Settings
        self.PAYMENT_INSTRUCTIONS: str = os.getenv(
            "PAYMENT_INSTRUCTIONS",
            "Karta: 4097 8300 8570 5586 (Behro'zbek Rahimjonov)"
        ).replace("\\n", "\n")
        
        # Referral program settings
        self.REFERRAL_REWARD_PERCENT: int = int(os.getenv("REFERRAL_REWARD_PERCENT", "10"))
        
        # Required channel subscription settings
        self.REQUIRED_CHANNEL_ID: str = os.getenv("REQUIRED_CHANNEL_ID", "")
        self.REQUIRED_CHANNEL_LINK: str = os.getenv("REQUIRED_CHANNEL_LINK", "https://t.me/+Bir_i2Ty_ioxM2Ey")

settings = Settings()
