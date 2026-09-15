import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'очень_секретный_ключ_123')

    # Supabase PostgreSQL
    DATABASE_URL = os.environ.get('DATABASE_URL', '')

    # Настройки Venice.ai
    API_KEY = os.environ.get('VENICE_API_KEY', '')
    API_URL = "https://api.venice.ai/api/v1/chat/completions"
    MODEL_NAME = "zai-org-glm-4.7"
    EMBEDDING_URL = "https://api.venice.ai/api/v1/embeddings"
    EMBEDDING_MODEL = "text-embedding-bge-m3"
