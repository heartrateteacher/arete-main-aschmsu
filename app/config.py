import os
import re

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'очень_секретный_ключ_123')

    # Supabase PostgreSQL
    DATABASE_URL = os.environ.get('DATABASE_URL', '')
    
    if DATABASE_URL.startswith('postgres://'):
        DATABASE_URL = DATABASE_URL.replace('postgres://', 'postgresql://', 1)
    
    if DATABASE_URL and 'sslmode' not in DATABASE_URL:
        DATABASE_URL += '?sslmode=require'

    # Supabase Storage — извлекаем project_ref из DATABASE_URL
    SUPABASE_KEY = os.environ.get('SUPABASE_KEY', os.environ.get('SUPABASE_SERVICE_KEY', ''))
    SUPABASE_STORAGE_BUCKET = os.environ.get('SUPABASE_STORAGE_BUCKET', 'chat-images')
    
    SUPABASE_URL = os.environ.get('SUPABASE_URL', '')
    if not SUPABASE_URL and DATABASE_URL:
        match = re.search(r'postgres\.([a-z0-9]+):', DATABASE_URL)
        if match:
            SUPABASE_URL = f'https://{match.group(1)}.supabase.co'

    # === Настройки Venice.ai API ===
    API_KEY = os.environ.get('VENICE_API_KEY', '')
    API_URL = "https://api.venice.ai/api/v1/chat/completions"
    MODEL_NAME = "openai-gpt-6-luna"
    
    # Эмбеддинги (RAG)
    EMBEDDING_URL = "https://api.venice.ai/api/v1/embeddings"
    EMBEDDING_MODEL = "text-embedding-bge-m3"
    
    # === Генерация изображений ===
    # Документация: https://docs.venice.ai/api-reference/api-images-generate
    IMAGE_API_URL = "https://api.venice.ai/api/v1/images/generation"
    IMAGE_MODEL = "flux"  # Можно использовать 'flux' или 'sdxl' или другие доступные
