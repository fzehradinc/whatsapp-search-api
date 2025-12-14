# Google Sheets Kurulum Kilavuzu

Basit 2 sutunlu sistem: **Gorsel Dosyasi** | **WhatsApp Mesaji**

## Hizli Baslangic (5 Dakika)

### Adim 1: Google Sheets Olustur

1. [Google Sheets](https://sheets.google.com) ac
2. Yeni tablo olustur
3. Sutunlari ayarla:
   - A1: `Gorsel Dosyasi`
   - B1: `WhatsApp Mesaji`

### Adim 2: Ornek Veri Ekle

```
| Gorsel Dosyasi         | WhatsApp Mesaji                              |
|------------------------|----------------------------------------------|
| elbise1.webp           | Kareli Uzun Elbise                           |
|                        |                                              |
|                        | Fiyat: 1.299 TL                              |
|                        | Stok: Var (15 adet)                          |
|                        | Bedenler: S, M, L, XL                        |
|                        | Renk: Pembe-Siyah Kareli                     |
|                        |                                              |
|                        | Siparis: bit.ly/siparis123                   |
|------------------------|----------------------------------------------|
| kahverengi_elbise_2.webp | Kahverengi Blazer Elbise                   |
|                        |                                              |
|                        | Fiyat: 1.599 TL                              |
|                        | Stok: Var (8 adet)                           |
|                        | Bedenler: S, M, L                            |
|                        |                                              |
|                        | Siparis: bit.ly/siparis456                   |
```

### Adim 3: Google Cloud Kurulumu

1. [Google Cloud Console](https://console.cloud.google.com) ac
2. Yeni proje olustur: "gorsel-arama"
3. API'leri aktive et:
   - Google Sheets API
   - Google Drive API

### Adim 4: Service Account Olustur

1. IAM & Admin > Service Accounts
2. "Create Service Account" tikla
3. Isim: "gorsel-arama-bot"
4. Role: Editor
5. "Create Key" > JSON > Indir
6. Dosyayi `credentials.json` olarak kaydet

### Adim 5: Sheets'i Paylas

1. Google Sheets'e don
2. "Paylas" butonuna tikla
3. Service account email'ini ekle (credentials.json icinde)
4. "Editor" yetkisi ver

### Adim 6: .env Dosyasini Guncelle

```
GOOGLE_SHEET_URL=https://docs.google.com/spreadsheets/d/YOUR_SHEET_ID/edit
```

### Adim 7: Kutuphaneleri Kur

```bash
py -m pip install gspread google-auth
```

### Adim 8: Test Et

```bash
py -m src.google_sheets_manager
```

---

## Alternatif: credentials.json Olmadan

Google Sheets API yerine CSV export kullanabilirsiniz:

1. Google Sheets'te File > Download > CSV
2. `products.csv` olarak kaydet
3. Sistem otomatik okuyacak

---

## Kullanim

### Vektorizasyon (Tek Sefer)

```bash
py -m src.simple_search --vectorize
```

### Arama Testi

```bash
py -m src.simple_search images/test.jpg
```

### Bot Baslat

```bash
py simple_whatsapp_bot.py
```

---

## Ornek WhatsApp Mesaji Formati

```
Kareli Uzun Elbise

Fiyat: 1.299 TL
Stok: Var (15 adet)
Bedenler: S, M, L, XL
Renk: Pembe-Siyah Kareli

Ozellikler:
- Uzun kollu
- Kemer detayli
- Gunluk kullanim

Siparis icin: bit.ly/siparis123
```

---

## Sorun Giderme

### "credentials.json bulunamadi"
- Google Cloud'dan JSON key indirdiniz mi?
- Dosya adi dogru mu?

### "Permission denied"
- Sheets'i service account ile paylastiniz mi?
- Editor yetkisi verdiniz mi?

### "Spreadsheet not found"
- URL dogru mu?
- Sheets public mi veya paylasimli mi?

---

## Avantajlar

- Kolay guncelleme: Mesaji Sheets'te degistir, aninda yansir
- Ekip erisimi: Herkes duzenleyebilir
- Basit yapi: Sadece 2 sutun
- Gercek zamanli: Her aramada guncel mesaj
- Otomatik yedekleme: Google yedekliyor

