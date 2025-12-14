# Gorsel Arama Sistemi - OpenAI Vision API

3 adimda calisan gorsel arama sistemi.

## Hizli Baslangic

### 1. Kurulum
```bash
pip install -r requirements.txt
```

### 2. API Key Ayarla
```bash
copy .env.example .env
# .env dosyasini duzenleyip API key'inizi ekleyin
```

### 3. Gorselleri Ekle
`images/` klasorune test gorsellerinizi koyun (JPG, PNG, WEBP).

### 4. Testi Calistir

**WINDOWS (En Kolay):**
```
run.bat
```
veya cift tikla!

**Alternatif:**
```bash
py test_system.py
```

**Mac/Linux:**
```bash
python test_system.py
```

## Gorsel ile Arama (Image-to-Image)

Musteri urun fotografi gonderir, sistem eslesmyi bulur:

```bash
py test_image_search.py
```

Belirli bir gorsel ile ara:
```bash
py test_image_search.py images/test_urun.jpg
```

Iki gorseli karsilastir:
```bash
py test_image_search.py images/urun1.jpg images/urun2.jpg
```

## 📂 Dosya Yapısı

- `test_system.py` - Hızlı test (TEK KOMUT)
- `src/vectorize.py` - Görselleri vektörize et
- `src/search.py` - Arama yap
- `images/` - Test görselleri buraya

## 🎯 Kullanım

### Otomatik Test:
```bash
python test_system.py
```

### Sadece Vektörizasyon:
```bash
python -m src.vectorize
```

### Sadece Arama:
```bash
python -m src.search
```

## 💰 Maliyet

3 görsel + 5 test sorgusu: ~$0.05 (5 kuruş)

## 📊 Örnek Çıktı

```
🔍 ARAMA: 'kırmızı elbise'
────────────────────────────────────────
1. 🟢 89.2% | urun_1.jpg | Kırmızı saten...
2. 🟡 65.3% | urun_3.jpg | Pembe elbise...
```

## 🔧 Sorun Giderme

**"API key bulunamadı"**
→ .env dosyasını oluşturdunuz mu?

**"Görsel bulunamadı"**
→ images/ klasörüne görsel eklediniz mi?

## 📝 Notlar

- Türkçe sorgu destekler
- 3-300 görsel için optimize
- ChromaDB local çalışır
- API key gizli kalır (.gitignore)
