import uuid
import requests
from app.config import Config

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def upload_image_to_storage(file_data, filename, content_type):
    """
    Загружает файл в Supabase Storage.
    Возвращает публичный URL или None при ошибке.
    """
    if not Config.SUPABASE_URL or not Config.SUPABASE_KEY:
        print("[ERROR] Supabase URL или KEY не настроены")
        return None

    ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else 'png'
    storage_filename = f"{uuid.uuid4().hex}.{ext}"
    bucket = Config.SUPABASE_STORAGE_BUCKET

    upload_url = f"{Config.SUPABASE_URL}/storage/v1/object/{bucket}/{storage_filename}"
    public_url = f"{Config.SUPABASE_URL}/storage/v1/object/public/{bucket}/{storage_filename}"

    headers = {
        "Authorization": f"Bearer {Config.SUPABASE_KEY}",
        "Content-Type": content_type,
        "x-upsert": "true"
    }

    try:
        resp = requests.post(upload_url, headers=headers, data=file_data, timeout=30)
        if resp.status_code in (200, 201):
            return public_url
        else:
            print(f"[ERROR] Supabase upload {resp.status_code}: {resp.text[:300]}")
            return None
    except Exception as e:
        print(f"[ERROR] Storage upload exception: {e}")
        return None

def delete_image_from_storage(file_url):
    """Удаляет файл из Supabase Storage по публичному URL."""
    if not Config.SUPABASE_URL or not Config.SUPABASE_KEY:
        return False

    bucket = Config.SUPABASE_STORAGE_BUCKET
    # Извлекаем имя файла из URL
    prefix = f"{Config.SUPABASE_URL}/storage/v1/object/public/{bucket}/"
    if not file_url.startswith(prefix):
        return False
    filename = file_url[len(prefix):]

    delete_url = f"{Config.SUPABASE_URL}/storage/v1/object/{bucket}/{filename}"
    headers = {"Authorization": f"Bearer {Config.SUPABASE_KEY}"}

    try:
        resp = requests.delete(delete_url, headers=headers, timeout=15)
        return resp.status_code in (200, 204)
    except Exception:
        return False
