"""
Urun bilgilerini yoneten sistem
"""
import json
import sys
from pathlib import Path
from rich.console import Console

# Windows encoding fix
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except:
        pass

console = Console(force_terminal=True, legacy_windows=False)


class ProductManager:
    def __init__(self, products_file="products.json"):
        self.products_file = products_file
        self.products = self.load_products()
    
    def load_products(self):
        """Urun bilgilerini yukle"""
        if Path(self.products_file).exists():
            with open(self.products_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # ID ve dosya adi ile indexle
                products_by_id = {}
                products_by_file = {}
                
                for p in data['products']:
                    products_by_id[p['id']] = p
                    products_by_file[p['image_file']] = p
                
                return {
                    'by_id': products_by_id,
                    'by_file': products_by_file,
                    'list': data['products']
                }
        return {'by_id': {}, 'by_file': {}, 'list': []}
    
    def get_product_by_id(self, product_id: str):
        """ID ile urun bilgilerini al"""
        return self.products['by_id'].get(product_id)
    
    def get_product_by_file(self, filename: str):
        """Dosya adi ile urun bilgilerini al"""
        return self.products['by_file'].get(filename)
    
    def get_all_products(self):
        """Tum urunleri listele"""
        return self.products['list']
    
    def get_whatsapp_message(self, product_id: str = None, filename: str = None):
        """WhatsApp mesajini hazirla"""
        product = None
        
        if product_id:
            product = self.get_product_by_id(product_id)
        elif filename:
            product = self.get_product_by_file(filename)
        
        if product and 'whatsapp_message' in product:
            return product['whatsapp_message']
        
        return None
    
    def format_product_info(self, product: dict) -> str:
        """Urun bilgilerini formatla"""
        if not product:
            return "Urun bilgisi bulunamadi"
        
        info = f"""
{'='*50}
URUN: {product.get('name', 'Bilinmiyor')}
{'='*50}
Kategori: {product.get('category', '-')} / {product.get('subcategory', '-')}
Fiyat: {product.get('price', '-')} {product.get('currency', 'TL')}
Stok: {product.get('stock', '-')} ({product.get('stock_quantity', 0)} adet)
Bedenler: {', '.join(product.get('sizes', []))}
Renkler: {', '.join(product.get('colors', []))}
Malzeme: {product.get('material', '-')}
Marka: {product.get('brand', '-')}

Ozellikler:
{chr(10).join(['  - ' + f for f in product.get('features', [])])}
{'='*50}
"""
        return info
    
    def print_product_info(self, product: dict):
        """Urun bilgilerini ekrana yazdir"""
        if not product:
            console.print("[red]Urun bilgisi bulunamadi[/red]")
            return
        
        console.print(f"\n[bold cyan]{'='*50}[/bold cyan]")
        console.print(f"[bold green]URUN: {product.get('name', 'Bilinmiyor')}[/bold green]")
        console.print(f"[bold cyan]{'='*50}[/bold cyan]")
        console.print(f"Kategori: {product.get('category', '-')} / {product.get('subcategory', '-')}")
        console.print(f"[bold yellow]Fiyat: {product.get('price', '-')} {product.get('currency', 'TL')}[/bold yellow]")
        console.print(f"Stok: {product.get('stock', '-')} ({product.get('stock_quantity', 0)} adet)")
        console.print(f"Bedenler: {', '.join(product.get('sizes', []))}")
        console.print(f"Renkler: {', '.join(product.get('colors', []))}")
        console.print(f"Malzeme: {product.get('material', '-')}")
        console.print(f"Marka: {product.get('brand', '-')}")
        console.print("\n[bold]Ozellikler:[/bold]")
        for feature in product.get('features', []):
            console.print(f"  [green]+[/green] {feature}")
        console.print(f"[bold cyan]{'='*50}[/bold cyan]")
    
    def print_whatsapp_message(self, product: dict):
        """WhatsApp mesajini goster"""
        if not product:
            return
        
        msg = product.get('whatsapp_message', '')
        if msg:
            console.print("\n[bold magenta]WHATSAPP MESAJI:[/bold magenta]")
            console.print(f"[dim]{'─'*50}[/dim]")
            console.print(msg)
            console.print(f"[dim]{'─'*50}[/dim]")
    
    def add_product(self, product: dict):
        """Yeni urun ekle"""
        self.products['by_id'][product['id']] = product
        self.products['by_file'][product['image_file']] = product
        self.products['list'].append(product)
        self.save_products()
    
    def save_products(self):
        """Urunleri dosyaya kaydet"""
        with open(self.products_file, 'w', encoding='utf-8') as f:
            json.dump({'products': self.products['list']}, f, ensure_ascii=False, indent=2)
        console.print(f"[green]Urunler kaydedildi: {self.products_file}[/green]")


# CLI kullanimi
if __name__ == "__main__":
    pm = ProductManager()
    
    console.print("\n[bold blue]URUN LISTESI[/bold blue]")
    console.print("=" * 50)
    
    for product in pm.get_all_products():
        pm.print_product_info(product)
        pm.print_whatsapp_message(product)

