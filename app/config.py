import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'очень_секретный_ключ_123')

    # Supabase PostgreSQL
    DATABASE_URL = os.environ.get('DATABASE_URL', '')
    
    # Нормализуем postgres:// → postgresql://
    if DATABASE_URL.startswith('postgres://'):
        DATABASE_URL = DATABASE_URL.replace('postgres://', 'postgresql://', 1)
    
    # Принудительно IPv4 (если ещё не добавлен sslmode)
    if DATABASE_URL and 'sslmode' not in DATABASE_URL:
        DATABASE_URL += '?sslmode=require'
    elif DATABASE_URL and 'sslmode' in DATABASE_URL:
        # уже есть, ничего не делаем
        pass

    # Настройки Venice.ai
    API_KEY = os.environ.get('VENICE_API_KEY', '')
    API_URL = "https://api.venice.ai/api/v1/chat/completions"
    MODEL_NAME = "openai-gpt-6-luna"
    EMBEDDING_URL = "https://api.venice.ai/api/v1/embeddings"
    EMBEDDING_MODEL = "text-embedding-bge-m3"
