"""
Google Drive Gorsel Yoneticisi
==============================
Gorselleri Drive'dan indirir
Local images/ klasoru KULLANILMAZ

Kullanim:
    from src.google_drive_manager import GoogleDriveManager
    manager = GoogleDriveManager()
    file_path = manager.download_image(drive_url)
"""

import sys
import os
import io
import re
from pathlib import Path

# Windows encoding fix
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except:
        pass

try:
    from google.oauth2.service_account import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaIoBaseDownload
    GOOGLE_API_AVAILABLE = True
except ImportError:
    GOOGLE_API_AVAILABLE = False

from rich.console import Console

console = Console(force_terminal=True, legacy_windows=False)


class GoogleDriveManager:
    """
    Google Drive ile gorsel yonetimi
    
    Tum gorseller Google Drive'da tutulur
    Sistem otomatik indirir ve isler
    """
    
    def __init__(self, credentials_file: str = "credentials.json"):
        """
        Google Drive baglantisi
        
        Args:
            credentials_file: Service account JSON dosyasi
        """
        self.credentials_file = credentials_file
        self.service = None
        
        if not GOOGLE_API_AVAILABLE:
            console.print("[yellow]Google API kutuphaneleri yuklu degil.[/yellow]")
            console.print("[cyan]Kurmak icin: py -m pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib[/cyan]")
            return
        
        self._connect()
    
    def _connect(self):
        """Google Drive'a baglan"""
        if not GOOGLE_API_AVAILABLE:
            return False
        
        try:
            scopes = [
                'https://www.googleapis.com/auth/drive.readonly'
            ]
            
            if os.path.exists(self.credentials_file):
                creds = Credentials.from_service_account_file(
                    self.credentials_file,
                    scopes=scopes
                )
                self.service = build('drive', 'v3', credentials=creds)
                console.print("[green]Google Drive baglantisi basarili[/green]")
                return True
            else:
                console.print(f"[yellow]credentials.json bulunamadi[/yellow]")
                console.print("[cyan]README_GOOGLE_DRIVE_SHEETS.md dosyasina bakin[/cyan]")
                return False
                
        except Exception as e:
            console.print(f"[red]Google Drive baglanti hatasi: {e}[/red]")
            return False
    
    def extract_file_id(self, drive_url: str) -> str:
        """
        Drive URL'den file ID cikar
        
        Desteklenen formatlar:
        - https://drive.google.com/file/d/FILE_ID/view
        - https://drive.google.com/open?id=FILE_ID
        - https://drive.google.com/uc?id=FILE_ID
        - FILE_ID (sadece ID)
        """
        # Zaten sadece ID ise
        if re.match(r'^[a-zA-Z0-9_-]+$', drive_url) and len(drive_url) > 20:
            return drive_url
        
        patterns = [
            r'/file/d/([a-zA-Z0-9_-]+)',
            r'id=([a-zA-Z0-9_-]+)',
            r'/d/([a-zA-Z0-9_-]+)',
            r'uc\?id=([a-zA-Z0-9_-]+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, drive_url)
            if match:
                return match.group(1)
        
        raise ValueError(f"Gecerli Drive URL degil: {drive_url}")
    
    def get_file_info(self, drive_url: str) -> dict:
        """
        Drive dosyasi hakkinda bilgi al
        
        Returns:
            dict: {name, mimeType, size}
        """
        if not self.service:
            return {'success': False, 'error': 'Drive bagli degil'}
        
        try:
            file_id = self.extract_file_id(drive_url)
            file_info = self.service.files().get(
                fileId=file_id,
                fields='name, mimeType, size'
            ).execute()
            
            return {
                'success': True,
                'name': file_info.get('name'),
                'mimeType': file_info.get('mimeType'),
                'size': file_info.get('size')
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def download_image(self, drive_url: str, save_path: str = None) -> str:
        """
        Drive'dan gorseli indir
        
        Args:
            drive_url: Google Drive linki
            save_path: Kaydedilecek yer (opsiyonel)
        
        Returns:
            Indirilen dosya yolu
        """
        if not self.service:
            raise Exception("Google Drive bagli degil")
        
        # File ID'yi cikar
        file_id = self.extract_file_id(drive_url)
        
        # Dosya bilgisi al
        file_info = self.service.files().get(
            fileId=file_id,
            fields='name, mimeType'
        ).execute()
        
        file_name = file_info['name']
        
        # Kaydedilecek yol
        if save_path is None:
            # Temp klasorune kaydet
            temp_dir = Path("temp_images")
            temp_dir.mkdir(exist_ok=True)
            save_path = str(temp_dir / f"temp_{file_name}")
        
        # Indir
        request = self.service.files().get_media(fileId=file_id)
        
        fh = io.BytesIO()
        downloader = MediaIoBaseDownload(fh, request)
        
        done = False
        while not done:
            status, done = downloader.next_chunk()
        
        # Kaydet
        with open(save_path, 'wb') as f:
            f.write(fh.getvalue())
        
        return save_path
    
    def download_image_to_memory(self, drive_url: str) -> bytes:
        """
        Drive'dan gorseli memory'ye indir (dosya kaydetmeden)
        
        Args:
            drive_url: Google Drive linki
        
        Returns:
            Gorsel byte'lari
        """
        if not self.service:
            raise Exception("Google Drive bagli degil")
        
        file_id = self.extract_file_id(drive_url)
        
        request = self.service.files().get_media(fileId=file_id)
        
        fh = io.BytesIO()
        downloader = MediaIoBaseDownload(fh, request)
        
        done = False
        while not done:
            status, done = downloader.next_chunk()
        
        return fh.getvalue()
    
    def test_connection(self, drive_url: str = None) -> dict:
        """
        Drive baglantisini test et
        
        Args:
            drive_url: Test edilecek URL (opsiyonel)
        """
        if not self.service:
            return {
                'success': False,
                'error': 'Google Drive bagli degil. credentials.json kontrol edin.'
            }
        
        # Genel baglanti testi
        try:
            about = self.service.about().get(fields='user').execute()
            result = {
                'success': True,
                'user': about.get('user', {}).get('emailAddress', 'Bilinmiyor'),
                'connection': 'OK'
            }
            
            # Belirli URL test et
            if drive_url:
                file_info = self.get_file_info(drive_url)
                if file_info['success']:
                    result['file_test'] = {
                        'success': True,
                        'file_name': file_info['name'],
                        'mime_type': file_info['mimeType']
                    }
                else:
                    result['file_test'] = {
                        'success': False,
                        'error': file_info['error']
                    }
            
            return result
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def list_folder_files(self, folder_id: str) -> list:
        """
        Drive klasorundeki dosyalari listele
        
        Args:
            folder_id: Klasor ID'si
        
        Returns:
            list: [{id, name, mimeType}]
        """
        if not self.service:
            return []
        
        try:
            results = self.service.files().list(
                q=f"'{folder_id}' in parents and mimeType contains 'image/'",
                fields="files(id, name, mimeType)",
                pageSize=1000
            ).execute()
            
            return results.get('files', [])
            
        except Exception as e:
            console.print(f"[red]Klasor listeleme hatasi: {e}[/red]")
            return []
    
    def cleanup_temp_files(self):
        """Gecici dosyalari temizle"""
        temp_dir = Path("temp_images")
        if temp_dir.exists():
            for file in temp_dir.glob("temp_*"):
                try:
                    file.unlink()
                except:
                    pass
            console.print("[green]Gecici dosyalar temizlendi[/green]")


# Basit kullanim icin global instance
_drive_manager = None

def get_drive_manager() -> GoogleDriveManager:
    """Global GoogleDriveManager instance'i al"""
    global _drive_manager
    if _drive_manager is None:
        _drive_manager = GoogleDriveManager()
    return _drive_manager


# CLI kullanimi
if __name__ == "__main__":
    console.print("[cyan]Google Drive Baglanti Testi[/cyan]\n")
    
    manager = GoogleDriveManager()
    result = manager.test_connection()
    
    if result['success']:
        console.print(f"[green]Baglanti basarili![/green]")
        console.print(f"Kullanici: {result.get('user', 'Bilinmiyor')}")
    else:
        console.print(f"[red]Baglanti hatasi: {result.get('error')}[/red]")
        console.print("\n[yellow]Kontrol edilecekler:[/yellow]")
        console.print("1. credentials.json dosyasi mevcut mu?")
        console.print("2. Google Drive API etkin mi?")
        console.print("3. Service account'a dosya paylasimi yapildi mi?")

