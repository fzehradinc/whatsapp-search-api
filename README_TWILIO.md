# Twilio WhatsApp Entegrasyonu Kurulum Kilavuzu

Bu kilavuz, gercek WhatsApp entegrasyonunu adim adim anlatir.

## Gereksinimler

- Twilio hesabi (ucretsiz deneme mevcut)
- ngrok (local test icin)
- Python twilio kutuphanesi

## Adim 1: Twilio Hesabi Olusturma

1. [twilio.com](https://www.twilio.com/try-twilio) adresine gidin
2. Ucretsiz hesap olusturun
3. Telefon numaranizi dogrulayin
4. Dashboard'a erisin

## Adim 2: WhatsApp Sandbox Aktivasyonu

1. Twilio Console'da **Messaging > Try it out > Send a WhatsApp message** gidin
2. Sandbox'u aktive edin
3. Size verilen kodu not edin (ornek: `join example-sandbox`)
4. Telefonunuzdan **+1 415 523 8886** numarasina bu kodu gonderin

## Adim 3: API Bilgilerini Alma

1. Twilio Console'da **Account > API keys & tokens** gidin
2. Su bilgileri not edin:
   - **Account SID**: ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
   - **Auth Token**: xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

## Adim 4: .env Dosyasini Guncelleme

`.env` dosyaniza su satirlari ekleyin:

```
# Twilio Credentials
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_WHATSAPP_NUMBER=+14155238886
```

## Adim 5: Twilio Kutuphanesini Kurma

```bash
py -m pip install twilio
```

## Adim 6: ngrok Kurulumu (Local Test Icin)

### Windows:

1. [ngrok.com](https://ngrok.com/download) adresinden indirin
2. ZIP'i acin
3. `ngrok.exe`'yi proje klasorune koyun

### Veya Chocolatey ile:

```bash
choco install ngrok
```

### ngrok Hesabi:

1. [ngrok.com](https://ngrok.com) adresinde ucretsiz hesap olusturun
2. Auth token'i alin
3. Calistirin: `ngrok config add-authtoken YOUR_TOKEN`

## Adim 7: Sistemi Baslatma

### Terminal 1 - Flask API:

```bash
py twilio_whatsapp.py
```

### Terminal 2 - ngrok:

```bash
ngrok http 5000
```

ngrok size bir public URL verecek:
```
Forwarding    https://abc123.ngrok.io -> http://localhost:5000
```

## Adim 8: Twilio Webhook Ayari

1. Twilio Console'da **Messaging > Settings > WhatsApp sandbox settings** gidin
2. **WHEN A MESSAGE COMES IN** alanina ngrok URL'inizi girin:
   ```
   https://abc123.ngrok.io/whatsapp
   ```
3. Method: **POST** secin
4. **Save** tiklayin

## Adim 9: Test Etme

1. Telefonunuzdan Twilio sandbox numarasina (+1 415 523 8886) bir urun fotografi gonderin
2. Bot gorseli analiz edecek ve urun bilgilerini donecek

## Ornek Mesajlasma

```
SIZ: [Urun fotografi gonderdiniz]

BOT: Urun bulundu! (Benzerlik: %85.2)

Kareli Uzun Elbise

Fiyat: 1.299 TL
Stok: Var (15 adet)
Bedenler: S, M, L, XL
Renk: Pembe-Siyah Kareli

Ozellikler:
- Uzun kollu
- Kemer detayli
- Gunluk kullanim icin ideal
```

## Sorun Giderme

### "Twilio credentials bulunamadi"
- `.env` dosyasini kontrol edin
- TWILIO_ACCOUNT_SID ve TWILIO_AUTH_TOKEN dogru mu?

### "ngrok baglantisi yok"
- ngrok calistigini kontrol edin
- Yeni URL aldiysaniz Twilio'da guncelleyin

### "Gorsel indirilemedi"
- Twilio auth bilgileri dogru mu?
- Gorsel boyutu cok buyuk olabilir (max 5MB)

### "Urun bulunamadi"
- Veritabaninda urun var mi? `py db_manager.py --stats`
- Gorsel net mi?

## Production Icin

### 1. Gercek WhatsApp Numarasi Alin

Twilio'dan gercek WhatsApp numarasi satin alin (sandbox yerine).

### 2. Webhook URL'i Kalici Yapin

- Heroku, AWS, veya baska bir cloud servisine deploy edin
- SSL sertifikasi (HTTPS) zorunlu

### 3. WhatsApp Business API

Daha profesyonel kullanim icin WhatsApp Business API'ye gecin.

## Maliyet

### Twilio Fiyatlandirmasi (2024):

- WhatsApp mesaji gonderme: ~$0.005/mesaj
- WhatsApp mesaji alma: Ucretsiz
- Sandbox: Ucretsiz (test icin)

### Ornek Maliyet (Aylik 1000 mesaj):

- Gelen mesajlar: Ucretsiz
- Giden mesajlar: 1000 x $0.005 = $5/ay

## Guvenlik Onerileri

1. `.env` dosyasini `.gitignore`'a ekleyin
2. Twilio Auth Token'i gizli tutun
3. Rate limiting ekleyin
4. Webhook URL'ini dogrulayin (Twilio signature)

## Destek

- Twilio Docs: https://www.twilio.com/docs/whatsapp
- Twilio Support: https://support.twilio.com

