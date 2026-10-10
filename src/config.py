from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')

    OPENAI_API_KEY: str = ''
    LLM_PROVIDER: str = 'openai'
    LLM_MODEL: str = 'gpt-4o-mini'

    TESSERACT_CMD: str = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
    OCR_LANG: str = 'fra+eng'

    CONFIDENCE_THRESHOLD: float = 0.75
    STORAGE_DIR: str = './data'
    MAX_FILE_SIZE_MB: int = 20


settings = Settings()