from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite+pysqlite:///./local.db"
    jwt_secret: str = "dev-secret"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    ncp_access_key: str = ""
    ncp_secret_key: str = ""
    object_storage_endpoint: str = "https://kr.object.ncloudstorage.com"
    object_storage_region: str = "kr-standard"
    object_storage_bucket: str = "lecnote"

    clova_speech_invoke_url: str = ""
    clova_speech_secret: str = ""
    clova_studio_api_key: str = ""
    clova_studio_request_id: str = ""
    clova_ocr_invoke_url: str = ""
    clova_ocr_secret: str = ""

    max_audio_mb: int = 100
    max_pdf_mb: int = 20


settings = Settings()
