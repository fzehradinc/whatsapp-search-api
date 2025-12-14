# Google Drive + Sheets Tam Entegrasyon

## GENEL BAKIS

Bu sistem tamamen Google ekosisteminde calisir:
- **Gorseller**: Google Drive'da
- **Urun Verileri**: Google Sheets'te
- **Local Dosya**: GEREKMIYOR

```
Google Drive                    Google Sheets
+------------------+           +---------------------------+
| Urun Gorselleri  |           | A: Gorsel URL             |
| - elbise1.webp   |  <---->   | B: WhatsApp Mesaji        |
| - elbise2.webp   |           +---------------------------+
| - ... (5000)     |
+------------------+
```

---

## ADIM 1: Google Cloud Console Kurulumu

### 1.1 Yeni Proje Olustur
1. https://console.cloud.google.com adresine git
2. Ust menuden "Select a project" > "New Project"
3. Proje adi: `gorsel-arama-sistemi`
4. "Create" tikla

### 1.2 API'leri Etkinlestir
1. Sol menuden "APIs & Services" > "Enable APIs and Services"
2. Ara ve etkinlestir:
   - **Google Sheets API**
   - **Google Drive API**

### 1.3 Service Account Olustur
1. Sol menuden "APIs & Services" > "Credentials"
2. "Create Credentials" > "Service Account"
3. Bilgileri doldur:
   - Name: `gorsel-arama-bot`
   - ID: `gorsel-arama-bot`
4. "Create and Continue"
5. Role: "Editor" sec
6. "Done"

### 1.4 JSON Key Indir
1. Olusturulan service account'a tikla
2. "Keys" sekmesi
3. "Add Key" > "Create new key"
4. "JSON" sec > "Create"
5. Indirilen dosyayi `credentials.json` olarak proje klasorune kaydet

---

## ADIM 2: Google Drive Kurulumu

### 2.1 Klasor Olustur
1. Google Drive'i ac: https://drive.google.com
2. "Yeni" > "Klasor"
3. Klasor adi: `Urun Gorselleri`

### 2.2 Gorselleri Yukle
1. Klasoru ac
2. Tum gorselleri surukle-birak (drag & drop)
3. 5000 gorsel bile olsa toplu yukleme yapabilirsiniz

### 2.3 Service Account'a Erisim Ver
1. Klasore sag tikla > "Paylas"
2. `credentials.json` dosyasindaki `client_email` adresini ekle
   (ornek: `gorsel-arama-bot@gorsel-arama-sistemi.iam.gserviceaccount.com`)
3. "Editor" yetkisi ver
4. "Gonder"

### 2.4 Gorsel Linklerini Al
Her gorsel icin:
1. Gorsele sag tikla > "Baglanti al"
2. "Baglantiya sahip olan herkes" sec
3. "Baglantiyi kopyala"

**TOPLU LINK ALMA:**
1. Tum gorselleri sec (Ctrl+A)
2. Sag tikla > "Baglanti al"
3. Paylas ayarlarini yap
4. Her gorsel icin link olusturulur

---

## ADIM 3: Google Sheets Kurulumu

### 3.1 Yeni Sheet Olustur
1. https://sheets.google.com
2. "Bos" tablo olustur
3. Isim: `Urun Veritabani`

### 3.2 Sutunlari Ayarla
Ilk satir (basliklar):
```
A1: Gorsel URL
B1: WhatsApp Mesaji
```

### 3.3 Verileri Gir
```
A2: https://drive.google.com/file/d/1ABC...XYZ/view?usp=sharing
B2: Kareli Uzun Elbise
    Fiyat: 1.299 TL
    Stok: Var
    Beden: S, M, L, XL
    Siparis: 0532 XXX XX XX

A3: https://drive.google.com/file/d/2DEF...UVW/view?usp=sharing
B3: Siyah Deri Ceket
    Fiyat: 2.499 TL
    Stok: Var
    Beden: M, L
    Siparis: 0532 XXX XX XX
```

### 3.4 Service Account'a Erisim Ver
1. "Paylas" butonuna tikla
2. Service account email'ini ekle
3. "Editor" yetkisi ver
4. "Gonder"

### 3.5 Sheet URL'ini Kaydet
Tarayici adres cubugundaki URL'i kopyala:
```
https://docs.google.com/spreadsheets/d/1AbCdEfGhIjKlMnOpQrStUvWxYz/edit
```

---

## ADIM 4: Sistem Konfigurasyonu

### 4.1 .env Dosyasini Guncelle
```env
# OpenAI
OPENAI_API_KEY=sk-proj-...

# Google Sheets URL
GOOGLE_SHEET_URL=https://docs.google.com/spreadsheets/d/1AbCdEfGhIjKlMnOpQrStUvWxYz/edit

# ChromaDB
CHROMA_DB_PATH=./chroma_db
COLLECTION_NAME=product_images

# OpenAI Modelleri
VISION_MODEL=gpt-4o
EMBEDDING_MODEL=text-embedding-3-small
MAX_TOKENS=300
```

### 4.2 credentials.json Kontrol
Proje klasorunde `credentials.json` dosyasinin oldugunu dogrula.

---

## ADIM 5: Kutuphaneleri Kur

```bash
py -m pip install -r requirements.txt
```

Veya sadece Google kutuphaneleri:
```bash
py -m pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib gspread
```

---

## ADIM 6: Vektorizasyon

### Google Drive Modunda Calistir
```bash
py -m src.vectorize --google-drive
```

Bu komut:
1. Google Sheets'e baglanir
2. Tum URL + Mesaj ciftlerini okur
3. Her URL icin Drive'dan gorseli indirir
4. Vision API ile analiz eder
5. Embedding olusturur
6. ChromaDB'ye kaydeder

### Ilerleme Ciktisi
```
Google Sheets'e baglaniliyor...
Google Sheets baglantisi basarili
Google Drive'a baglaniliyor...
Google Drive baglantisi basarili
150 urun bulundu

Vektorize ediliyor... [################] 100%
Indiriliyor: https://drive.google.com/file/d/1ABC...
Urun 1 basarili
...

============================================================
VEKTORIZASYON TAMAMLANDI
============================================================
Basarili: 150
Hatali: 0
Toplam: 150
============================================================
```

---

## ADIM 7: Test

### Baglanti Testi
```bash
py test_google_drive.py
```

### Arama Testi
```bash
py -m src.search --image test_image.jpg
```

### WhatsApp Bot Testi
```bash
py simple_whatsapp_bot.py
```

---

## HATA GIDERME

### "credentials.json bulunamadi"
- Dosyanin proje klasorunde oldugunu kontrol et
- Dosya adinin dogru oldugunu kontrol et

### "Google Sheets baglanti hatasi"
- Sheet URL'inin dogru oldugunu kontrol et
- Service account'a paylasim yapildigini kontrol et
- Google Sheets API'nin etkin oldugunu kontrol et

### "Google Drive baglanti hatasi"
- Google Drive API'nin etkin oldugunu kontrol et
- Gorsel dosyalarinin paylasildigini kontrol et
- "Anyone with the link" ayarinin yapildigini kontrol et

### "File not found" (Drive)
- Gorsel linkinin gecerli oldugunu kontrol et
- Gorselin silinmedigini kontrol et
- Paylasim ayarlarini kontrol et

---

## MALIYET TAHMINI (5000 Urun)

| Islem | Birim Fiyat | Miktar | Toplam |
|-------|-------------|--------|--------|
| Vision API | ~$0.01/gorsel | 5000 | ~$50 |
| Embedding | ~$0.0001/text | 5000 | ~$0.50 |
| **TOPLAM** | | | **~$50-55** |

*Not: Tek seferlik maliyet. Guncelleme yapilmadikca tekrar odeme gerekmez.*

---

## AVANTAJLAR

1. **Tamamen Cloud**: Local depolama gerekmez
2. **Kolay Guncelleme**: Sheets'te degistir, sistem okur
3. **Toplu Yukleme**: 5000 gorseli drag & drop
4. **Ekip Calismasi**: Herkes Sheets'i duzenleyebilir
5. **Otomatik Yedekleme**: Google otomatik yedekler
6. **Olceklenebilir**: Sinirsiz gorsel destegi

---

## ORNEK GOOGLE SHEETS FORMATI

| Gorsel URL | WhatsApp Mesaji |
|------------|-----------------|
| https://drive.google.com/file/d/1ABC.../view | Kareli Uzun Elbise<br>Fiyat: 1.299 TL<br>Stok: Var |
| https://drive.google.com/file/d/2DEF.../view | Siyah Deri Ceket<br>Fiyat: 2.499 TL<br>Stok: Var |
| https://drive.google.com/file/d/3GHI.../view | Beyaz Gomlek<br>Fiyat: 599 TL<br>Stok: Var |

---

## SONRAKI ADIMLAR

1. [x] Google Cloud Console kurulumu
2. [x] API'leri etkinlestir
3. [x] Service Account olustur
4. [x] credentials.json indir
5. [ ] Google Drive klasoru olustur
6. [ ] Gorselleri yukle
7. [ ] Google Sheets olustur
8. [ ] Verileri gir
9. [ ] Vektorizasyon calistir
10. [ ] Test et

