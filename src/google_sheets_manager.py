"""
Google Sheets Entegrasyon - Drive URL Destekli
==============================================
2 sutun: Gorsel URL (Drive linki) | WhatsApp Mesaji

YENi MiMARi:
- Local images/ klasoru KULLANILMAZ
- Tum gorseller Google Drive'da
- Sheets sadece URL + Mesaj tutar

Kullanim:
    from src.google_sheets_manager import GoogleSheetsManager
    manager = GoogleSheetsManager(sheet_url)
    products = manager.load_products_with_drive_urls()
"""

import sys
import os
from pathlib import Path

# Windows encoding fix
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except:
        pass

try:
    import gspread
    from google.oauth2.service_account import Credentials
    GSPREAD_AVAILABLE = True
except ImportError:
    GSPREAD_AVAILABLE = False

from rich.console import Console

console = Console(force_terminal=True, legacy_windows=False)


class GoogleSheetsManager:
    """
    Google Sheets ile urun yonetimi
    
    YENI YAPI (Drive URL):
    | Gorsel URL                              | WhatsApp Mesaji |
    |-----------------------------------------|-----------------|
    | https://drive.google.com/file/d/ABC123  | Mesaj...        |
    
    ESKI YAPI (Local - hala destekleniyor):
    | Gorsel Dosyasi | WhatsApp Mesaji |
    |----------------|-----------------|
    | elbise1.webp   | Mesaj...        |
    """
    
    def __init__(self, sheet_url: str = None, credentials_file: str = "credentials.json"):
        """
        Google Sheets baglantisi
        
        Args:
            sheet_url: Google Sheets URL'i (veya .env'den GOOGLE_SHEET_URL)
            credentials_file: Service account JSON dosyasi
        """
        self.sheet_url = sheet_url or os.getenv("GOOGLE_SHEET_URL")
        self.credentials_file = credentials_file
        self.sheet = None
        self._products_cache = None
        
        if not GSPREAD_AVAILABLE:
            console.print("[yellow]gspread kutuphanesi yuklu degil.[/yellow]")
            console.print("[cyan]Kurmak icin: py -m pip install gspread google-auth[/cyan]")
            return
        
        if self.sheet_url:
            self._connect()
    
    def _connect(self):
        """Google Sheets'e baglan"""
        if not GSPREAD_AVAILABLE:
            return False
        
        try:
            # Credentials
            scopes = [
                'https://www.googleapis.com/auth/spreadsheets',
                'https://www.googleapis.com/auth/drive'
            ]
            
            if os.path.exists(self.credentials_file):
                creds = Credentials.from_service_account_file(
                    self.credentials_file,
                    scopes=scopes
                )
                self.client = gspread.authorize(creds)
                self.sheet = self.client.open_by_url(self.sheet_url).sheet1
                console.print("[green]Google Sheets baglantisi basarili[/green]")
                return True
            else:
                console.print(f"[yellow]credentials.json bulunamadi[/yellow]")
                console.print("[cyan]README_GOOGLE_SHEETS.md dosyasina bakin[/cyan]")
                return False
                
        except Exception as e:
            console.print(f"[red]Google Sheets baglanti hatasi: {e}[/red]")
            return False
    
    def load_products(self, use_cache: bool = True) -> dict:
        """
        Tum urunleri yukle
        
        Returns:
            dict: {gorsel_dosyasi: whatsapp_mesaji}
        """
        if use_cache and self._products_cache is not None:
            return self._products_cache
        
        if not self.sheet:
            console.print("[yellow]Google Sheets bagli degil, local dosya kullaniliyor[/yellow]")
            return self._load_from_local()
        
        try:
            # Tum veriyi al
            records = self.sheet.get_all_records()
            
            # Basit dictionary'ye cevir
            products = {}
            for record in records:
                # Sutun isimlerini kontrol et
                gorsel = record.get('Gorsel Dosyasi') or record.get('Görsel Dosyası') or record.get('gorsel_dosyasi')
                mesaj = record.get('WhatsApp Mesaji') or record.get('WhatsApp Mesajı') or record.get('whatsapp_mesaji')
                
                if gorsel and mesaj:
                    products[gorsel] = mesaj
            
            self._products_cache = products
            return products
            
        except Exception as e:
            console.print(f"[red]Veri okuma hatasi: {e}[/red]")
            return self._load_from_local()
    
    def _load_from_local(self) -> dict:
        """Local products.json'dan yukle (fallback)"""
        import json
        
        products_file = Path("products.json")
        if products_file.exists():
            with open(products_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            products = {}
            for p in data.get('products', []):
                gorsel = p.get('image_file')
                mesaj = p.get('whatsapp_message')
                if gorsel and mesaj:
                    products[gorsel] = mesaj
            
            return products
        
        return {}
    
    def get_message(self, gorsel_dosyasi: str) -> str:
        """Gorsel icin WhatsApp mesajini al"""
        products = self.load_products()
        return products.get(gorsel_dosyasi)
    
    def add_product(self, gorsel_dosyasi: str, whatsapp_mesaji: str):
        """Yeni urun ekle"""
        if not self.sheet:
            console.print("[red]Google Sheets bagli degil[/red]")
            return False
        
        try:
            self.sheet.append_row([gorsel_dosyasi, whatsapp_mesaji])
            self._products_cache = None  # Cache'i temizle
            console.print(f"[green]Eklendi: {gorsel_dosyasi}[/green]")
            return True
        except Exception as e:
            console.print(f"[red]Ekleme hatasi: {e}[/red]")
            return False
    
    def update_product(self, gorsel_dosyasi: str, whatsapp_mesaji: str):
        """Mevcut urunu guncelle"""
        if not self.sheet:
            return False
        
        try:
            # Gorseli bul
            cell = self.sheet.find(gorsel_dosyasi)
            if cell:
                # Mesaji guncelle (B sutunu)
                self.sheet.update_cell(cell.row, 2, whatsapp_mesaji)
                self._products_cache = None
                console.print(f"[green]Guncellendi: {gorsel_dosyasi}[/green]")
                return True
            else:
                console.print(f"[yellow]{gorsel_dosyasi} bulunamadi[/yellow]")
                return False
        except Exception as e:
            console.print(f"[red]Guncelleme hatasi: {e}[/red]")
            return False
    
    def get_all_image_files(self) -> list:
        """Tum gorsel dosya isimlerini al"""
        return list(self.load_products().keys())
    
    def load_products_with_drive_urls(self, use_cache: bool = True) -> list:
        """
        Google Sheets'ten urunleri yukle (Drive URL'leri ile)
        
        YENI FORMAT - Tamamen Google ekosisteminde calisir:
        - Gorseller Google Drive'da
        - URL'ler Google Sheets'te
        
        Returns:
            list: [{'drive_url': str, 'whatsapp_message': str, 'row_index': int}]
        """
        if use_cache and hasattr(self, '_drive_products_cache') and self._drive_products_cache is not None:
            return self._drive_products_cache
        
        if not self.sheet:
            console.print("[yellow]Google Sheets bagli degil[/yellow]")
            return []
        
        try:
            # Tum veriyi al
            records = self.sheet.get_all_records()
            
            products = []
            for idx, record in enumerate(records, start=2):  # Header row = 1
                # Yeni format: Gorsel URL
                drive_url = (
                    record.get('Gorsel URL') or 
                    record.get('Görsel URL') or 
                    record.get('gorsel_url') or
                    record.get('Drive URL') or
                    record.get('drive_url')
                )
                
                # WhatsApp mesaji
                mesaj = (
                    record.get('WhatsApp Mesaji') or 
                    record.get('WhatsApp Mesajı') or 
                    record.get('whatsapp_mesaji') or
                    record.get('Mesaj') or
                    record.get('mesaj')
                )
                
                if drive_url and mesaj:
                    products.append({
                        'drive_url': drive_url,
                        'whatsapp_message': mesaj,
                        'row_index': idx
                    })
            
            self._drive_products_cache = products
            return products
            
        except Exception as e:
            console.print(f"[red]Veri okuma hatasi: {e}[/red]")
            return []
    
    def get_drive_url_by_row(self, row_index: int) -> str:
        """Belirli satirdaki Drive URL'ini al"""
        if not self.sheet:
            return None
        try:
            return self.sheet.cell(row_index, 1).value  # A sutunu
        except:
            return None
    
    def get_message_by_row(self, row_index: int) -> str:
        """Belirli satirdaki WhatsApp mesajini al"""
        if not self.sheet:
            return None
        try:
            return self.sheet.cell(row_index, 2).value  # B sutunu
        except:
            return None
    
    def add_product_with_drive_url(self, drive_url: str, whatsapp_mesaji: str):
        """Drive URL ile yeni urun ekle"""
        if not self.sheet:
            console.print("[red]Google Sheets bagli degil[/red]")
            return False
        
        try:
            self.sheet.append_row([drive_url, whatsapp_mesaji])
            self._drive_products_cache = None  # Cache'i temizle
            console.print(f"[green]Eklendi: {drive_url[:50]}...[/green]")
            return True
        except Exception as e:
            console.print(f"[red]Ekleme hatasi: {e}[/red]")
            return False
    
    def refresh_drive_cache(self):
        """Drive URL cache'i yenile"""
        self._drive_products_cache = None
        return self.load_products_with_drive_urls(use_cache=False)
    
    def get_product_count_drive(self) -> int:
        """Drive URL'li urun sayisini al"""
        return len(self.load_products_with_drive_urls())
    
    def refresh_cache(self):
        """Cache'i yenile"""
        self._products_cache = None
        return self.load_products(use_cache=False)
    
    def get_product_count(self) -> int:
        """Urun sayisini al"""
        return len(self.load_products())


# Basit kullanim icin global instance
_sheets_manager = None

def get_sheets_manager() -> GoogleSheetsManager:
    """Global GoogleSheetsManager instance'i al"""
    global _sheets_manager
    if _sheets_manager is None:
        _sheets_manager = GoogleSheetsManager()
    return _sheets_manager


# CLI kullanimi
if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    
    sheet_url = os.getenv("GOOGLE_SHEET_URL")
    
    if not sheet_url:
        console.print("[yellow]GOOGLE_SHEET_URL .env dosyasinda bulunamadi[/yellow]")
        console.print("\n[cyan]Ornek .env:[/cyan]")
        console.print("GOOGLE_SHEET_URL=https://docs.google.com/spreadsheets/d/xxxxx")
        sys.exit(1)
    
    manager = GoogleSheetsManager(sheet_url)
    products = manager.load_products()
    
    console.print(f"\n[green]{len(products)} urun yuklendi:[/green]\n")
    
    for gorsel, mesaj in list(products.items())[:5]:  # Ilk 5
        console.print(f"[cyan]{gorsel}:[/cyan]")
        console.print(mesaj[:100] + "..." if len(mesaj) > 100 else mesaj)
        console.print("-" * 60)
    
    if len(products) > 5:
        console.print(f"... ve {len(products) - 5} urun daha")

