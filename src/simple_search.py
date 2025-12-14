"""
Basit Gorsel Arama - Google Sheets Entegrasyonlu
================================================
Musteri gorsel gonderir -> Eslesme bulunur -> WhatsApp mesaji doner

Kullanim:
    from src.simple_search import SimpleImageSearch
    searcher = SimpleImageSearch()
    result = searcher.search(customer_image_path)
    print(result['whatsapp_mesaji'])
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

sys.path.insert(0, str(Path(__file__).parent.parent))

from openai import OpenAI
import chromadb
from dotenv import load_dotenv

from .utils import image_to_base64, get_env_variable
from .google_sheets_manager import GoogleSheetsManager

from rich.console import Console

console = Console(force_terminal=True, legacy_windows=False)

load_dotenv()


class SimpleImageSearch:
    """
    Basit gorsel arama sistemi
    
    Workflow:
    1. Musteri gorsel gonderir
    2. Vision API ile analiz edilir
    3. ChromaDB'de aranir
    4. Google Sheets'ten WhatsApp mesaji alinir
    5. Mesaj dondurulur
    """
    
    def __init__(self):
        # OpenAI
        self.client = OpenAI(api_key=get_env_variable("OPENAI_API_KEY"))
        self.vision_model = get_env_variable("VISION_MODEL", "gpt-4o")
        self.embedding_model = get_env_variable("EMBEDDING_MODEL", "text-embedding-3-small")
        
        # ChromaDB
        self.chroma_client = chromadb.PersistentClient(
            path=get_env_variable("CHROMA_DB_PATH", "./chroma_db")
        )
        self.collection = self.chroma_client.get_or_create_collection(
            name=get_env_variable("COLLECTION_NAME", "product_images")
        )
        
        # Google Sheets (opsiyonel)
        self.sheets_manager = GoogleSheetsManager()
    
    def analyze_image(self, image_path: str) -> str:
        """Gorseli Vision API ile analiz et"""
        base64_image = image_to_base64(image_path)
        
        response = self.client.chat.completions.create(
            model=self.vision_model,
            messages=[{
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "Bu urunu kisa ve oz acikla. Renk, tur, stil."
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}
                    }
                ]
            }],
            max_tokens=150
        )
        
        return response.choices[0].message.content
    
    def get_embedding(self, text: str) -> list:
        """Metin icin embedding al"""
        response = self.client.embeddings.create(
            model=self.embedding_model,
            input=text
        )
        return response.data[0].embedding
    
    def search(self, query_image_path: str, top_k: int = 1) -> dict:
        """
        Gorsel ile ara ve WhatsApp mesajini dondur
        
        Args:
            query_image_path: Musteri gorseli
            top_k: Kac sonuc donsun
        
        Returns:
            {
                'success': True/False,
                'similarity': '85.2',
                'gorsel_dosyasi': 'elbise1.webp',
                'whatsapp_mesaji': '...'
            }
        """
        try:
            # 1. Gorseli analiz et
            console.print("[cyan]Gorsel analiz ediliyor...[/cyan]")
            description = self.analyze_image(query_image_path)
            
            # 2. Embedding al
            query_embedding = self.get_embedding(description)
            
            # 3. ChromaDB'de ara
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k
            )
            
            # 4. Sonuc var mi?
            if not results['ids'][0]:
                return {
                    'success': False,
                    'message': 'Eslesme bulunamadi'
                }
            
            # 5. En iyi eslesme
            metadata = results['metadatas'][0][0]
            distance = results['distances'][0][0]
            similarity = max(0, (1 - distance / 2)) * 100
            
            gorsel_dosyasi = metadata.get('gorsel_dosyasi') or metadata.get('file_name')
            
            # 6. WhatsApp mesajini al
            # Oncelik: metadata > Google Sheets > fallback
            whatsapp_mesaji = metadata.get('whatsapp_mesaji')
            
            if not whatsapp_mesaji:
                # Google Sheets'ten al
                whatsapp_mesaji = self.sheets_manager.get_message(gorsel_dosyasi)
            
            if not whatsapp_mesaji:
                # Fallback: aciklama kullan
                whatsapp_mesaji = f"Urun bulundu!\n\nAciklama: {metadata.get('description', 'Bilgi yok')}"
            
            return {
                'success': True,
                'similarity': f"{similarity:.1f}",
                'gorsel_dosyasi': gorsel_dosyasi,
                'whatsapp_mesaji': whatsapp_mesaji,
                'description': description
            }
            
        except Exception as e:
            console.print(f"[red]Arama hatasi: {e}[/red]")
            return {
                'success': False,
                'message': str(e)
            }
    
    def search_and_print(self, query_image_path: str):
        """Ara ve sonuclari yazdir"""
        console.print(f"\n[bold blue]GORSEL ARAMA[/bold blue]")
        console.print(f"Sorgu: {query_image_path}")
        console.print("-" * 50)
        
        result = self.search(query_image_path)
        
        if result['success']:
            console.print(f"[green]ESLESME BULUNDU![/green]")
            console.print(f"Benzerlik: [bold]{result['similarity']}%[/bold]")
            console.print(f"Gorsel: {result['gorsel_dosyasi']}")
            console.print("\n[bold magenta]WHATSAPP MESAJI:[/bold magenta]")
            console.print("-" * 50)
            console.print(result['whatsapp_mesaji'])
            console.print("-" * 50)
        else:
            console.print(f"[red]{result.get('message', 'Hata')}[/red]")
        
        return result


def vectorize_from_sheets(sheet_url: str = None):
    """
    Google Sheets'teki tum urunleri vektorize et
    
    Args:
        sheet_url: Google Sheets URL (veya .env'den)
    """
    from rich.progress import track
    
    console.print("[bold cyan]GOOGLE SHEETS VEKTORIZASYON[/bold cyan]")
    console.print("=" * 50)
    
    # Sheets baglantisi
    sheets_manager = GoogleSheetsManager(sheet_url)
    products = sheets_manager.load_products()
    
    if not products:
        console.print("[red]Urun bulunamadi![/red]")
        return
    
    console.print(f"[green]{len(products)} urun bulundu[/green]\n")
    
    # OpenAI ve ChromaDB
    client = OpenAI(api_key=get_env_variable("OPENAI_API_KEY"))
    chroma_client = chromadb.PersistentClient(path=get_env_variable("CHROMA_DB_PATH", "./chroma_db"))
    collection = chroma_client.get_or_create_collection(name=get_env_variable("COLLECTION_NAME", "product_images"))
    
    success_count = 0
    
    for gorsel_dosyasi, whatsapp_mesaji in track(products.items(), description="Vektörize ediliyor..."):
        # Gorsel yolu
        image_path = Path("images") / gorsel_dosyasi
        
        if not image_path.exists():
            console.print(f"[yellow]{gorsel_dosyasi} bulunamadi, atlaniyor[/yellow]")
            continue
        
        try:
            # Vision API ile aciklama al
            base64_image = image_to_base64(str(image_path))
            
            response = client.chat.completions.create(
                model=get_env_variable("VISION_MODEL", "gpt-4o"),
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Bu urunu Turkce kisa acikla."},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}
                    ]
                }],
                max_tokens=150
            )
            
            description = response.choices[0].message.content
            
            # Embedding al
            emb_response = client.embeddings.create(
                model=get_env_variable("EMBEDDING_MODEL", "text-embedding-3-small"),
                input=description
            )
            embedding = emb_response.data[0].embedding
            
            # ID olustur
            image_id = gorsel_dosyasi.replace('.', '_').replace(' ', '_')
            
            # Mevcut kaydi sil (guncelleme icin)
            try:
                collection.delete(ids=[image_id])
            except:
                pass
            
            # ChromaDB'ye kaydet
            collection.add(
                ids=[image_id],
                embeddings=[embedding],
                metadatas=[{
                    "gorsel_dosyasi": gorsel_dosyasi,
                    "whatsapp_mesaji": whatsapp_mesaji,
                    "description": description,
                    "file_name": gorsel_dosyasi
                }]
            )
            
            success_count += 1
            console.print(f"[green]{gorsel_dosyasi}[/green]")
            
        except Exception as e:
            console.print(f"[red]{gorsel_dosyasi} hatasi: {e}[/red]")
    
    console.print(f"\n[bold green]{success_count}/{len(products)} urun vektorize edildi![/bold green]")


# CLI
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "--vectorize":
            # Google Sheets'ten vektorize et
            sheet_url = sys.argv[2] if len(sys.argv) > 2 else None
            vectorize_from_sheets(sheet_url)
        else:
            # Gorsel ile ara
            searcher = SimpleImageSearch()
            searcher.search_and_print(sys.argv[1])
    else:
        console.print("""
[bold]Kullanim:[/bold]
  py -m src.simple_search images/test.jpg     # Gorsel ile ara
  py -m src.simple_search --vectorize         # Google Sheets'ten vektorize et
        """)

