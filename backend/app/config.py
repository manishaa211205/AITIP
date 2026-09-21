from pathlib import Path
import json
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    AITIP_DB_PATH: str = "./data/aitip.db"
    AITIP_GRAPH_PATH: str = "./data/threat_graph.json"
    AITIP_MODEL_DIR: str = "./models"
    AITIP_MAX_UPLOAD_MB: int = 10
    AITIP_CORS_ORIGINS: str = "http://localhost:8501,http://localhost:8080"
    AITIP_FUSION_WEIGHTS: str = ""
    AITIP_BENIGN_THRESHOLD: float = 0.40
    AITIP_MALICIOUS_THRESHOLD: float = 0.70
    AITIP_EXPLANATION_MAX_FEATURES: int = 8
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origins(self):
        return [x.strip() for x in self.AITIP_CORS_ORIGINS.split(",") if x.strip()]

    @property
    def fusion_weights(self):
        if not self.AITIP_FUSION_WEIGHTS:
            return None
        try:
            value = json.loads(self.AITIP_FUSION_WEIGHTS)
            return value if isinstance(value, dict) else None
        except json.JSONDecodeError:
            return None

settings = Settings()
Path(settings.AITIP_DB_PATH).parent.mkdir(parents=True, exist_ok=True)
Path(settings.AITIP_GRAPH_PATH).parent.mkdir(parents=True, exist_ok=True)
Path(settings.AITIP_MODEL_DIR).mkdir(parents=True, exist_ok=True)
