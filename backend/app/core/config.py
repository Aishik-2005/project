"""CivicPredict Core Configuration."""
from typing import List, Optional, Union
from pydantic import AnyHttpUrl, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "CivicPredict"
    VERSION: str = "1.0.0"
    DESCRIPTION: str = "Municipal Grievance SLA Breach Predictor & Proactive Escalation System"
    API_V1_STR: str = "/api/v1"
    
    # Security
    SECRET_KEY: str = "civicpredict_super_secure_jwt_secret_key_change_in_production_2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # Database (PostgreSQL + PostGIS)
    POSTGRES_SERVER: str = "localhost"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "postgres"
    POSTGRES_DB: str = "civicpredict"
    POSTGRES_PORT: int = 5432
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/civicpredict"
    SYNC_DATABASE_URL: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/civicpredict"
    TEST_DATABASE_URL: str = "sqlite+aiosqlite:///:memory:"
    
    # CORS
    FRONTEND_URL: Optional[str] = None
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost",
        "http://127.0.0.1",
        "http://localhost:3001",
    ]
    BACKEND_CORS_ORIGIN_REGEX: Optional[str] = r"^https://[a-zA-Z0-9-]+\.vercel\.app$"

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and not v.strip().startswith("["):
            return [i.strip().rstrip("/") for i in v.split(",") if i.strip()]
        if isinstance(v, list):
            return [str(i).strip().rstrip("/") for i in v if str(i).strip()]
        return v
    
    # Proactive Escalation & Dynamic Priority Weights
    # Formula: DPS = 0.40R + 0.25S + 0.20I + 0.15A
    DPS_WEIGHT_RISK: float = 0.40
    DPS_WEIGHT_SEVERITY: float = 0.25
    DPS_WEIGHT_IMPACT: float = 0.20
    DPS_WEIGHT_AGE: float = 0.15
    
    # Escalation Thresholds
    ESCALATION_LEVEL1_RISK_CUTOFF: float = 75.0  # Percentage
    ESCALATION_LEVEL2_OVERDUE_MINUTES: int = 0
    
    # Duplicate Detection
    DUPLICATE_SIMILARITY_THRESHOLD: float = 0.80
    DUPLICATE_DISTANCE_METERS: float = 150.0
    DUPLICATE_TIME_WINDOW_HOURS: int = 48
    
    # Model Artifacts Path
    MODEL_ARTIFACTS_DIR: str = "ml_artifacts"

    # Demo Auth
    DEMO_LOGIN_ENABLED: bool = True

    # Citizen OTP Verification (Gmail SMTP & Twilio / Fast2SMS)
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_FROM_EMAIL: Optional[str] = None
    SMS_PROVIDER: str = "twilio"  # "twilio" or "fast2sms"
    TWILIO_ACCOUNT_SID: Optional[str] = None
    TWILIO_AUTH_TOKEN: Optional[str] = None
    TWILIO_FROM_NUMBER: Optional[str] = None
    FAST2SMS_API_KEY: Optional[str] = None
    OTP_TTL_SECONDS: int = 300
    OTP_MAX_ATTEMPTS: int = 5
    OTP_RESEND_COOLDOWN_SECONDS: int = 60
    OTP_RATE_LIMIT_MAX_REQUESTS: int = 5
    OTP_RATE_LIMIT_WINDOW_SECONDS: int = 900
    OTP_VERIFICATION_TOKEN_MINUTES: int = 15

    # RAG & Gemini Knowledge Intelligence
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-2.5-flash"
    RAG_EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    RAG_CHUNK_SIZE_TOKENS: int = 600
    RAG_CHUNK_OVERLAP_TOKENS: int = 90
    RAG_TOP_K: int = 5
    RAG_RELEVANCE_THRESHOLD: float = 0.35
    RAG_STORAGE_DIR: str = "rag_store"
    RAG_MAX_FILE_SIZE_MB: int = 15

    # Supabase Managed Platform (PostgreSQL / Storage / Realtime / pgvector)
    SUPABASE_URL: Optional[str] = None
    SUPABASE_ANON_KEY: Optional[str] = None
    SUPABASE_SERVICE_ROLE_KEY: Optional[str] = None
    SUPABASE_STORAGE_BUCKET_ATTACHMENTS: str = "grievance-attachments"
    SUPABASE_STORAGE_BUCKET_RAG: str = "rag-documents"
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()
