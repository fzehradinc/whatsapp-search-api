"""
Yardımcı fonksiyonlar
"""
import base64
from pathlib import Path
from typing import List
from PIL import Image
import os
from dotenv import load_dotenv

load_dotenv()

def image_to_base64(image_path: str) -> str:
    """Görseli base64 string'e çevir"""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

def get_image_files(directory: str) -> List[Path]:
    """Dizindeki tüm görsel dosyalarını bul"""
    image_dir = Path(directory)
    extensions = ['*.jpg', '*.jpeg', '*.png', '*.webp']
    
    image_files = []
    for ext in extensions:
        image_files.extend(image_dir.glob(ext))
    
    return sorted(image_files)

def validate_image(image_path: str) -> bool:
    """Görselin geçerli olup olmadığını kontrol et"""
    try:
        img = Image.open(image_path)
        img.verify()
        return True
    except Exception:
        return False

def get_env_variable(key: str, default: str = None) -> str:
    """Environment variable'ı al"""
    value = os.getenv(key, default)
    if value is None:
        raise ValueError(f"{key} environment variable bulunamadı!")
    return value
