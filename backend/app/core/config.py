"""Application settings, read from environment variables or the backend/.env file."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Local demo database (see README / CLAUDE.md for how it is started)
    DATABASE_URL: str = "postgresql+psycopg://postgres:demo123@localhost:5433/insurance_db"

    # JWT settings — change JWT_SECRET_KEY for anything beyond a local demo
    JWT_SECRET_KEY: str = "change-this-demo-secret-key-please-32b"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120

    # Where uploaded claim documents are stored, and the size limit per file
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_MB: int = 5

    # Which services this process serves, comma separated (e.g. "user" or "claim,payment").
    # Empty = all seven (normal local development). Each Docker container sets one name.
    SERVICES: str = ""

    # Frontend address allowed to call the API (CORS)
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # ---- Assistant service ("Policy Help" RAG chatbot) ----
    ASSISTANT_ENABLED: bool = True
    # Chat model on Azure AI Foundry (OpenAI-compatible). The key lives only in .env — never log it.
    AZURE_FOUNDRY_ENDPOINT: str = ""
    AZURE_FOUNDRY_API_KEY: str = ""
    AZURE_CHAT_DEPLOYMENT: str = "gpt-4.1-mini-1"
    # Embeddings from the local Ollama server
    OLLAMA_URL: str = "http://localhost:11434"
    OLLAMA_EMBED_MODEL: str = "nomic-embed-text"
    EMBED_DIM: int = 768
    # Knowledge documents uploaded by the admin (PDF/DOCX)
    KNOWLEDGE_MAX_MB: int = 15

    # ---- AI claim assessment ----
    # The AI may approve a claim on its own only up to this payout (₹); bigger claims always go to an admin.
    CLAIM_AUTO_APPROVE_LIMIT: float = 100000


settings = Settings()
