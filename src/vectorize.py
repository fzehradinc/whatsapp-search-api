"""
Gorselleri vektorize eden ana script

DESTEKLENEN MODLAR:
1. Local: images/ klasorunden (eski yontem)
2. Google Drive: Drive URL'lerinden (yeni yontem - onerilen)

Kullanim:
    # Local mod
    python -m src.vectorize
    
    # Google Drive mod
    python -m src.vectorize --google-drive
"""
import sys
import chromadb
from openai import OpenAI
from pathlib import Path
from rich.console import Console
from rich.progress import track
from .utils import image_to_base64, get_image_files, validate_image, get_env_variable

# Windows encoding fix
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except:
        pass

console = Console(force_terminal=True, legacy_windows=False)

class ImageVectorizer:
    def __init__(self):
        self.client = OpenAI(api_key=get_env_variable("OPENAI_API_KEY"))
        self.chroma_client = chromadb.PersistentClient(
            path=get_env_variable("CHROMA_DB_PATH", "./chroma_db")
        )
        self.collection = self.chroma_client.get_or_create_collection(
            name=get_env_variable("COLLECTION_NAME", "product_images")
        )
        self.vision_model = get_env_variable("VISION_MODEL", "gpt-4o")
        self.embedding_model = get_env_variable("EMBEDDING_MODEL", "text-embedding-3-small")
        
    def get_image_description(self, image_path: str) -> str:
        """Vision AI ile gorsel aciklamasi al"""
        base64_image = image_to_base64(image_path)
        
        response = self.client.chat.completions.create(
            model=self.vision_model,
            messages=[{
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "Bu urun gorselini Turkce, detayli ama ozlu acikla. Renk, stil, malzeme, kategori, ozellikler. Arama icin optimize edilmis aciklama yap."
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{base64_image}"
                        }
                    }
                ]
            }],
            max_tokens=int(get_env_variable("MAX_TOKENS", "300"))
        )
        
        return response.choices[0].message.content
    
    def text_to_embedding(self, text: str) -> list:
        """Text'i vektore cevir"""
        response = self.client.embeddings.create(
            model=self.embedding_model,
            input=text
        )
        return response.data[0].embedding
    
    def vectorize_image(self, image_path: Path, image_id: str):
        """Tek gorseli vektorize et ve kaydet"""
        # Gorsel aciklamasi al
        description = self.get_image_description(str(image_path))
        
        # Vektore cevir
        embedding = self.text_to_embedding(description)
        
        # ChromaDB'ye kaydet
        self.collection.add(
            ids=[image_id],
            embeddings=[embedding],
            metadatas=[{
                "description": description,
                "file_path": str(image_path),
                "file_name": image_path.name
            }]
        )
        
        return description
    
    def vectorize_all(self, image_directory: str = "images"):
        """Tum gorselleri vektorize et"""
        image_files = get_image_files(image_directory)
        
        if not image_files:
            console.print(f"[red]{image_directory}/ klasorunde gorsel bulunamadi![/red]")
            return
        
        console.print(f"[green]{len(image_files)} gorsel bulundu[/green]\n")
        
        results = []
        for idx, img_path in enumerate(track(image_files, description="Vektorize ediliyor..."), 1):
            if not validate_image(str(img_path)):
                console.print(f"[yellow]{img_path.name} gecerli bir gorsel degil, atlaniyor[/yellow]")
                continue
            
            try:
                image_id = f"img_{idx}_{img_path.stem}"
                description = self.vectorize_image(img_path, image_id)
                
                results.append({
                    "id": image_id,
                    "file": img_path.name,
                    "description": description
                })
                
                console.print(f"[green]{img_path.name}[/green]")
                console.print(f"   {description[:100]}...\n")
                
            except Exception as e:
                console.print(f"[red]{img_path.name} islenirken hata: {e}[/red]\n")
        
        console.print(f"\n[bold green]Toplam {len(results)} gorsel basariyla vektorize edildi![/bold green]")
        return results
    
    def vectorize_from_google_drive(self, sheet_url: str = None):
        """
        Google Sheets + Drive tam entegrasyon
        
        WORKFLOW:
        1. Sheets'ten URL + Mesaj listesini al
        2. Her URL icin Drive'dan gorseli indir
        3. Vision API ile aciklama olustur
        4. Embedding'e cevir
        5. ChromaDB'ye kaydet
        
        Args:
            sheet_url: Google Sheets URL'i (veya .env'den GOOGLE_SHEET_URL)
        """
        import os
        from .google_sheets_manager import GoogleSheetsManager
        from .google_drive_manager import GoogleDriveManager
        
        sheet_url = sheet_url or os.getenv("GOOGLE_SHEET_URL")
        
        if not sheet_url:
            console.print("[red]GOOGLE_SHEET_URL bulunamadi![/red]")
            console.print("[cyan].env dosyasina ekleyin veya parametre olarak verin[/cyan]")
            return
        
        console.print("[cyan]Google Sheets'e baglaniliyor...[/cyan]")
        sheets_manager = GoogleSheetsManager(sheet_url)
        
        console.print("[cyan]Google Drive'a baglaniliyor...[/cyan]")
        drive_manager = GoogleDriveManager()
        
        # Drive baglantisini test et
        drive_test = drive_manager.test_connection()
        if not drive_test['success']:
            console.print(f"[red]Drive baglanti hatasi: {drive_test.get('error')}[/red]")
            return
        
        # Tum urunleri al (Drive URL formati)
        products = sheets_manager.load_products_with_drive_urls()
        
        if not products:
            console.print("[red]Urun bulunamadi![/red]")
            console.print("[yellow]Google Sheets formatinizi kontrol edin:[/yellow]")
            console.print("Sutun A: Gorsel URL (Drive linki)")
            console.print("Sutun B: WhatsApp Mesaji")
            return
        
        console.print(f"[green]{len(products)} urun bulundu[/green]\n")
        
        success_count = 0
        error_count = 0
        
        # Her urunu isle
        for idx, product in enumerate(track(products, description="Vektorize ediliyor..."), 1):
            try:
                drive_url = product['drive_url']
                whatsapp_message = product['whatsapp_message']
                row_index = product['row_index']
                
                # Drive'dan gorseli indir
                console.print(f"[cyan]Indiriliyor: {drive_url[:60]}...[/cyan]")
                temp_image_path = drive_manager.download_image(
                    drive_url,
                    save_path=f"temp_images/temp_product_{idx}.jpg"
                )
                
                # Vision API ile aciklama al
                description = self.get_image_description(temp_image_path)
                
                # Embedding'e cevir
                embedding = self.text_to_embedding(description)
                
                # Benzersiz ID olustur
                product_id = f"drive_product_{row_index}"
                
                # ChromaDB'ye kaydet
                self.collection.add(
                    ids=[product_id],
                    embeddings=[embedding],
                    metadatas=[{
                        "drive_url": drive_url,
                        "whatsapp_message": whatsapp_message,
                        "description": description,
                        "row_index": row_index,
                        "source": "google_drive"
                    }]
                )
                
                # Gecici dosyayi sil
                try:
                    Path(temp_image_path).unlink()
                except:
                    pass
                
                console.print(f"[green]Urun {idx} basarili[/green]")
                success_count += 1
                
            except Exception as e:
                console.print(f"[red]Hata (urun {idx}): {e}[/red]")
                error_count += 1
        
        # Temizlik
        drive_manager.cleanup_temp_files()
        
        # Sonuc raporu
        console.print(f"\n[bold]{'='*60}[/bold]")
        console.print(f"[bold green]VEKTORIZASYON TAMAMLANDI[/bold green]")
        console.print(f"[bold]{'='*60}[/bold]")
        console.print(f"[green]Basarili: {success_count}[/green]")
        console.print(f"[red]Hatali: {error_count}[/red]")
        console.print(f"[cyan]Toplam: {len(products)}[/cyan]")
        console.print(f"[bold]{'='*60}[/bold]")
    
    def get_image_description_from_bytes(self, image_bytes: bytes) -> str:
        """Memory'deki gorsel icin aciklama al (dosya kaydetmeden)"""
        import base64
        base64_image = base64.b64encode(image_bytes).decode('utf-8')
        
        response = self.client.chat.completions.create(
            model=self.vision_model,
            messages=[{
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "Bu urun gorselini Turkce, detayli ama ozlu acikla. Renk, stil, malzeme, kategori, ozellikler. Arama icin optimize edilmis aciklama yap."
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{base64_image}"
                        }
                    }
                ]
            }],
            max_tokens=int(get_env_variable("MAX_TOKENS", "300"))
        )
        
        return response.choices[0].message.content


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Gorsel Vektorizasyon')
    parser.add_argument('--google-drive', action='store_true', 
                       help='Google Drive + Sheets modunu kullan')
    parser.add_argument('--local', action='store_true',
                       help='Local images/ klasorunu kullan (varsayilan)')
    parser.add_argument('--sheet-url', type=str,
                       help='Google Sheets URL (opsiyonel)')
    
    args = parser.parse_args()
    
    vectorizer = ImageVectorizer()
    
    if args.google_drive:
        console.print("[bold cyan]GOOGLE DRIVE MODU[/bold cyan]")
        console.print("Gorseller: Google Drive")
        console.print("Veri: Google Sheets\n")
        vectorizer.vectorize_from_google_drive(args.sheet_url)
    else:
        console.print("[bold cyan]LOCAL MOD[/bold cyan]")
        console.print("Gorseller: images/ klasoru\n")
        vectorizer.vectorize_all()
