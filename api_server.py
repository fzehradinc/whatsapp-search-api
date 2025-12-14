"""
WhatsApp Product Search API
Render.com için production-ready

Kullanim:
    python api_server.py

Endpoints:
    GET  /                    - API bilgisi
    GET  /health              - Saglik kontrolu
    POST /api/search-by-image - Gorsel arama
    GET  /api/vectorize-status - Veritabani durumu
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

# Proje root'unu path'e ekle
sys.path.insert(0, str(Path(__file__).parent))

from flask import Flask, request, jsonify
from flask_cors import CORS
from rich.console import Console
import requests
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)
console = Console(force_terminal=True, legacy_windows=False)

# ImageSearch baslat
image_search = None

def init_search():
    global image_search
    try:
        from src.search import ImageSearch
        image_search = ImageSearch()
        console.print("[green]ImageSearch hazir[/green]")
        return True
    except Exception as e:
        console.print(f"[red]ImageSearch hatasi: {e}[/red]")
        return False


@app.route('/', methods=['GET'])
def home():
    """Ana sayfa - API bilgisi"""
    return jsonify({
        'service': 'WhatsApp Product Search API',
        'version': '1.0.0',
        'status': 'running',
        'endpoints': {
            'health': 'GET /health',
            'search': 'POST /api/search-by-image',
            'status': 'GET /api/vectorize-status'
        }
    })


@app.route('/health', methods=['GET'])
def health():
    """Sistem saglik kontrolu"""
    return jsonify({
        'status': 'healthy',
        'service': 'WhatsApp Product Search API',
        'version': '1.0.0',
        'search_ready': image_search is not None
    })


@app.route('/api/search-by-image', methods=['POST'])
def search_by_image():
    """
    n8n'den gelen gorsel arama istegi
    
    Request Body:
        {
            "media_url": "https://...",
            "from_number": "whatsapp:+905..."
        }
    
    Response:
        {
            "success": true,
            "similarity": "85.2",
            "whatsapp_message": "...",
            "product_id": "...",
            "error": null
        }
    """
    try:
        data = request.json
        media_url = data.get('media_url')
        from_number = data.get('from_number', 'unknown')
        
        console.print(f"\n[bold cyan]{'='*60}[/bold cyan]")
        console.print(f"[cyan]YENI ARAMA ISTEGI[/cyan]")
        console.print(f"[cyan]Numara: {from_number}[/cyan]")
        console.print(f"[cyan]Media URL: {media_url[:50] if media_url else 'N/A'}...[/cyan]")
        console.print(f"[bold cyan]{'='*60}[/bold cyan]\n")
        
        # Validasyon
        if not media_url:
            console.print("[red]media_url eksik![/red]")
            return jsonify({
                'success': False,
                'error': 'media_url gerekli'
            }), 400
        
        if not image_search:
            console.print("[red]ImageSearch hazir degil![/red]")
            return jsonify({
                'success': False,
                'error': 'Arama servisi baslatılamadi'
            }), 500
        
        # Gorseli indir
        console.print(f"[cyan]Gorsel indiriliyor...[/cyan]")
        try:
            img_response = requests.get(media_url, timeout=30)
            
            if img_response.status_code != 200:
                console.print(f"[red]HTTP {img_response.status_code}[/red]")
                return jsonify({
                    'success': False,
                    'error': f'Gorsel indirilemedi (HTTP {img_response.status_code})'
                }), 400
        except requests.exceptions.Timeout:
            console.print("[red]Timeout[/red]")
            return jsonify({
                'success': False,
                'error': 'Gorsel indirme zaman asimi'
            }), 408
        except Exception as e:
            console.print(f"[red]{e}[/red]")
            return jsonify({
                'success': False,
                'error': f'Indirme hatasi: {str(e)}'
            }), 400
        
        # Gecici dosya - Render icin /tmp kullan
        safe_number = from_number.replace(':', '_').replace('+', '').replace('whatsapp_', '')
        
        # Windows vs Linux uyumlulugu
        if sys.platform == 'win32':
            temp_dir = Path("temp_images")
            temp_dir.mkdir(exist_ok=True)
            temp_path = str(temp_dir / f"search_{safe_number}.jpg")
        else:
            temp_path = f"/tmp/search_{safe_number}.jpg"
        
        with open(temp_path, 'wb') as f:
            f.write(img_response.content)
        
        console.print(f"[green]Gorsel kaydedildi: {temp_path}[/green]")
        
        # Arama
        console.print("[cyan]Arama yapiliyor...[/cyan]")
        result = image_search.search_by_image_simple(temp_path)
        
        # Temizlik
        try:
            Path(temp_path).unlink()
        except:
            pass
        
        # Response
        if result.get('success'):
            console.print(f"\n[bold green]ESLESME! %{result['similarity']}[/bold green]\n")
            
            return jsonify({
                'success': True,
                'similarity': result['similarity'],
                'whatsapp_message': result.get('whatsapp_message', 'Mesaj bulunamadi'),
                'product_id': result.get('product_id', 'unknown'),
                'gorsel_dosyasi': result.get('drive_url', ''),
                'description': result.get('description', ''),
                'error': None
            }), 200
        else:
            console.print(f"\n[yellow]ESLESME YOK[/yellow]\n")
            
            return jsonify({
                'success': False,
                'similarity': '0',
                'whatsapp_message': None,
                'error': result.get('error', 'Eslesme bulunamadi')
            }), 200
    
    except Exception as e:
        console.print(f"\n[bold red]HATA: {e}[/bold red]\n")
        import traceback
        console.print(traceback.format_exc())
        
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/vectorize-status', methods=['GET'])
def vectorize_status():
    """ChromaDB durum kontrolu"""
    try:
        import chromadb
        client = chromadb.PersistentClient(path="./chroma_db")
        collection = client.get_collection(name="product_images")
        
        count = collection.count()
        
        # Kaynaklari say
        results = collection.get(limit=count)
        drive_count = sum(1 for m in results['metadatas'] if m.get('source') == 'google_drive')
        
        return jsonify({
            'status': 'ok',
            'total_products': count,
            'drive_products': drive_count,
            'local_products': count - drive_count,
            'database': 'ChromaDB',
            'ready': count > 0
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e),
            'ready': False
        }), 200


@app.route('/api/test-search', methods=['GET'])
def test_search():
    """Basit arama testi - debug icin"""
    try:
        import chromadb
        client = chromadb.PersistentClient(path="./chroma_db")
        collection = client.get_collection(name="product_images")
        
        # Ilk urunu al
        results = collection.get(limit=1)
        
        if results['ids']:
            meta = results['metadatas'][0]
            return jsonify({
                'status': 'ok',
                'test_product': {
                    'id': results['ids'][0],
                    'whatsapp_message': meta.get('whatsapp_message', '')[:100] + '...',
                    'source': meta.get('source', 'unknown')
                }
            })
        else:
            return jsonify({
                'status': 'empty',
                'message': 'Veritabani bos'
            })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e)
        }), 500


# Uygulama baslatildiginda ImageSearch'u init et
with app.app_context():
    init_search()


if __name__ == '__main__':
    port = int(os.getenv('PORT', 5001))  # Render PORT env var kullanir
    
    console.print("\n[bold cyan]" + "="*60 + "[/bold cyan]")
    console.print("[bold cyan]WhatsApp Product Search API[/bold cyan]")
    console.print("[bold cyan]" + "="*60 + "[/bold cyan]\n")
    console.print(f"[green]Port: {port}[/green]")
    console.print(f"[green]Starting server...[/green]\n")
    
    app.run(
        host='0.0.0.0',
        port=port,
        debug=False  # Production'da False
    )

