"""
Vektor veritabaninda arama yapan script
Text query ve Image query destekli

DESTEKLENEN KAYNAKLAR:
- Local images/ (eski)
- Google Drive URL'leri (yeni - onerilen)

Arama sonucu direkt WhatsApp mesajini dondurur.
"""
import sys
import chromadb
from openai import OpenAI
from rich.console import Console
from rich.table import Table
from .utils import get_env_variable, image_to_base64

# Windows encoding fix
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except:
        pass

console = Console(force_terminal=True, legacy_windows=False)

class ImageSearch:
    def __init__(self):
        self.client = OpenAI(api_key=get_env_variable("OPENAI_API_KEY"))
        self.chroma_client = chromadb.PersistentClient(
            path=get_env_variable("CHROMA_DB_PATH", "./chroma_db")
        )
        
        try:
            self.collection = self.chroma_client.get_collection(
                name=get_env_variable("COLLECTION_NAME", "product_images")
            )
        except:
            console.print("[red]Vektor veritabani bulunamadi! Once gorselleri vektorize edin.[/red]")
            exit(1)
        
        self.embedding_model = get_env_variable("EMBEDDING_MODEL", "text-embedding-3-small")
        self.vision_model = get_env_variable("VISION_MODEL", "gpt-4o")
    
    def text_to_embedding(self, text: str) -> list:
        """Text'i vektore cevir"""
        response = self.client.embeddings.create(
            model=self.embedding_model,
            input=text
        )
        return response.data[0].embedding
    
    def analyze_image(self, image_path: str) -> str:
        """Gorseli Vision API ile analiz et ve aciklama al"""
        base64_image = image_to_base64(image_path)
        
        response = self.client.chat.completions.create(
            model=self.vision_model,
            messages=[{
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "Bu urunu Turkce, kisa ama detayli acikla. Renk, stil, kategori, ozellikler. Arama icin optimize edilmis aciklama yap."
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}
                    }
                ]
            }],
            max_tokens=200
        )
        
        return response.choices[0].message.content
    
    def search_by_image(self, query_image_path: str, top_k: int = 3):
        """
        Gonderilen gorsel ile veritabaninda arama yap
        
        SENARYO: Musteri bir urun fotografini gonderir
        Sistem bu fotografa en benzer urunleri bulur
        Direkt WhatsApp mesajini dondurur
        
        Args:
            query_image_path: Musterinin gonderdigi gorsel
            top_k: Kac sonuc dondursun
        
        Returns:
            En benzer urunler ve WhatsApp mesajlari
        """
        console.print(f"\n[cyan]Gorsel analiz ediliyor...[/cyan]")
        
        # 1. Gorseli Vision API ile acikla
        image_description = self.analyze_image(query_image_path)
        console.print(f"[green]Gorsel analizi:[/green] {image_description[:100]}...\n")
        
        # 2. Aciklamayi embedding'e cevir
        query_embedding = self.text_to_embedding(image_description)
        
        # 3. ChromaDB'de ara
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k
        )
        
        # 4. Formatli dondur
        formatted_results = []
        for i, (id, metadata, distance) in enumerate(zip(
            results['ids'][0],
            results['metadatas'][0],
            results['distances'][0]
        )):
            similarity = max(0, (1 - distance / 2)) * 100
            
            # Google Drive veya Local kaynak kontrolu
            is_drive = metadata.get('source') == 'google_drive'
            
            formatted_results.append({
                'product_id': id,
                'similarity': f"{similarity:.1f}",
                'description': metadata.get('description', ''),
                # Drive kaynak
                'drive_url': metadata.get('drive_url', ''),
                'whatsapp_message': metadata.get('whatsapp_message', ''),
                'row_index': metadata.get('row_index', 0),
                # Local kaynak (geriye uyumluluk)
                'file_name': metadata.get('file_name', ''),
                'file_path': metadata.get('file_path', ''),
                # Kaynak tipi
                'source': 'google_drive' if is_drive else 'local'
            })
        
        return formatted_results
    
    def search_by_image_simple(self, query_image_path: str) -> dict:
        """
        Basitlestirilmis gorsel arama - Sadece en iyi eslesme
        
        WhatsApp bot icin optimize edilmis.
        Direkt kullanilabilir mesaj dondurur.
        
        Args:
            query_image_path: Musterinin gonderdigi gorsel
        
        Returns:
            dict: {success, similarity, whatsapp_message} veya {success: False, error}
        """
        try:
            results = self.search_by_image(query_image_path, top_k=1)
            
            if not results:
                return {
                    'success': False,
                    'error': 'Eslesme bulunamadi'
                }
            
            best_match = results[0]
            similarity = float(best_match['similarity'])
            
            # Dusuk benzerlik kontrolu
            if similarity < 30:
                return {
                    'success': False,
                    'error': 'Yeterli benzerlik bulunamadi',
                    'similarity': best_match['similarity']
                }
            
            return {
                'success': True,
                'similarity': best_match['similarity'],
                'whatsapp_message': best_match['whatsapp_message'],
                'description': best_match['description'],
                'source': best_match['source'],
                'drive_url': best_match.get('drive_url', '')
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def search_by_drive_image(self, drive_url: str, top_k: int = 3):
        """
        Google Drive'daki bir gorsel ile arama yap
        
        Musteri Drive linki gonderirse bu metod kullanilir.
        
        Args:
            drive_url: Google Drive gorsel linki
            top_k: Kac sonuc dondursun
        """
        from .google_drive_manager import GoogleDriveManager
        
        console.print(f"\n[cyan]Drive'dan gorsel indiriliyor...[/cyan]")
        
        drive_manager = GoogleDriveManager()
        temp_path = drive_manager.download_image(drive_url, save_path="temp_query.jpg")
        
        try:
            results = self.search_by_image(temp_path, top_k)
            return results
        finally:
            # Gecici dosyayi temizle
            try:
                Path(temp_path).unlink()
            except:
                pass
    
    def search_by_image_and_print(self, query_image_path: str, top_k: int = 3, show_whatsapp: bool = True):
        """Gorsel ile arama yap ve sonuclari goster"""
        console.print(f"\n[bold blue]GORSEL ILE ARAMA[/bold blue]")
        console.print(f"Sorgu gorseli: {query_image_path}")
        console.print("-" * 60)
        
        results = self.search_by_image(query_image_path, top_k)
        
        if not results:
            console.print("[red]Sonuc bulunamadi![/red]")
            return results
        
        console.print("[bold green]ESLESME BULUNDU![/bold green]\n")
        
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Sira", style="dim", width=6)
        table.add_column("Benzerlik", justify="right", width=12)
        table.add_column("Kaynak", width=15)
        table.add_column("Aciklama", width=50)
        
        for i, result in enumerate(results, 1):
            similarity = float(result['similarity'])
            if similarity >= 70:
                status = "[YUKSEK]"
            elif similarity >= 50:
                status = "[ORTA]"
            else:
                status = "[DUSUK]"
            
            # Kaynak tipi
            source_info = "Google Drive" if result['source'] == 'google_drive' else "Local"
            
            table.add_row(
                f"{i}. {status}",
                f"{result['similarity']}%",
                source_info,
                result['description'][:80] + "..."
            )
        
        console.print(table)
        
        # En iyi eslesme icin WhatsApp mesajini goster
        if show_whatsapp and results:
            best_match = results[0]
            
            console.print("\n" + "=" * 60)
            console.print("[bold cyan]WHATSAPP MESAJI:[/bold cyan]")
            console.print("=" * 60)
            
            if best_match.get('whatsapp_message'):
                console.print(best_match['whatsapp_message'])
            else:
                console.print("[yellow]WhatsApp mesaji bulunamadi[/yellow]")
            
            console.print("=" * 60)
        
        return results
    
    def search(self, query: str, top_k: int = 3):
        """Query ile arama yap"""
        console.print(f"\n[bold blue]ARAMA:[/bold blue] '{query}'")
        console.print("-" * 60)
        
        # Query'yi vektore cevir
        query_embedding = self.text_to_embedding(query)
        
        # ChromaDB'de ara
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k
        )
        
        # Sonuclari goster
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Sira", style="dim", width=6)
        table.add_column("Benzerlik", justify="right", width=12)
        table.add_column("Dosya", width=25)
        table.add_column("Aciklama", width=50)
        
        for i, (id, metadata, distance) in enumerate(zip(
            results['ids'][0],
            results['metadatas'][0],
            results['distances'][0]
        ), 1):
            similarity = (1 - distance) * 100
            
            # Durum belirle
            if similarity >= 80:
                status = "[YUKSEK]"
            elif similarity >= 60:
                status = "[ORTA]"
            else:
                status = "[DUSUK]"
            
            table.add_row(
                f"{i}. {status}",
                f"{similarity:.1f}%",
                metadata['file_name'],
                metadata['description'][:80] + "..."
            )
        
        console.print(table)
        return results
    
    def interactive_search(self):
        """Interaktif arama modu"""
        console.print("\n[bold green]INTERAKTIF ARAMA MODU[/bold green]")
        console.print(f"Veritabaninda {self.collection.count()} urun var.\n")
        
        while True:
            query = console.input("[bold cyan]Aramak istediginiz urunu yazin (cikmak icin 'q'): [/bold cyan]")
            
            if query.lower() == 'q':
                console.print("\n[green]Gorusmek uzere![/green]")
                break
            
            if not query.strip():
                console.print("[yellow]Lutfen bir seyler yazin![/yellow]")
                continue
            
            self.search(query, top_k=3)
            console.print()

if __name__ == "__main__":
    import argparse
    from pathlib import Path
    
    parser = argparse.ArgumentParser(description='Gorsel Arama')
    parser.add_argument('--image', type=str, help='Aranacak gorsel dosyasi')
    parser.add_argument('--drive-url', type=str, help='Aranacak Drive URL')
    parser.add_argument('--interactive', action='store_true', help='Interaktif mod')
    
    args = parser.parse_args()
    
    searcher = ImageSearch()
    
    if args.image:
        if Path(args.image).exists():
            searcher.search_by_image_and_print(args.image)
        else:
            console.print(f"[red]Dosya bulunamadi: {args.image}[/red]")
    elif args.drive_url:
        results = searcher.search_by_drive_image(args.drive_url)
        if results:
            console.print("[green]Sonuclar:[/green]")
            for r in results:
                console.print(f"  - Benzerlik: {r['similarity']}%")
                console.print(f"    Mesaj: {r.get('whatsapp_message', 'Yok')[:100]}...")
    else:
        searcher.interactive_search()
