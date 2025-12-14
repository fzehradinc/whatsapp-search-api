# Production Deployment Kilavuzu

Sistemi canli ortama almak icin adim adim kilavuz.

## Deployment Secenekleri

| Platform | Zorluk | Maliyet | Onerilen |
|----------|--------|---------|----------|
| Heroku | Kolay | Ucretsiz-$7/ay | Baslangic |
| Railway | Kolay | $5/ay | Hizli |
| DigitalOcean | Orta | $5/ay | Olceklenebilir |
| AWS | Zor | Degisken | Enterprise |

---

## SECENEK 1: HEROKU (EN KOLAY)

### Adim 1: Heroku CLI Kurulumu

Windows:
```bash
# Chocolatey ile
choco install heroku-cli

# Veya https://devcenter.heroku.com/articles/heroku-cli adresinden indirin
```

### Adim 2: Heroku Hesabi

1. [heroku.com](https://heroku.com) adresinde hesap olusturun
2. Terminal'de giris yapin:
```bash
heroku login
```

### Adim 3: Git Repository Olusturun

```bash
cd gorsel_
git init
git add .
git commit -m "Initial commit"
```

### Adim 4: Heroku App Olusturun

```bash
heroku create gorsel-arama-bot
```

### Adim 5: Environment Variables Ayarlayin

```bash
heroku config:set OPENAI_API_KEY=sk-proj-xxxxx
heroku config:set TWILIO_ACCOUNT_SID=ACxxxxx
heroku config:set TWILIO_AUTH_TOKEN=xxxxx
heroku config:set TWILIO_WHATSAPP_NUMBER=+14155238886
heroku config:set CHROMA_DB_PATH=./chroma_db
heroku config:set COLLECTION_NAME=product_images
heroku config:set VISION_MODEL=gpt-4o
heroku config:set EMBEDDING_MODEL=text-embedding-3-small
```

### Adim 6: Deploy Edin

```bash
git push heroku main
```

### Adim 7: Uygulamayi Acin

```bash
heroku open
```

### Adim 8: Twilio Webhook Guncelleyin

Twilio Console'da webhook URL'ini guncelleyin:
```
https://gorsel-arama-bot.herokuapp.com/whatsapp
```

---

## SECENEK 2: RAILWAY (HIZLI)

### Adim 1: Railway Hesabi

1. [railway.app](https://railway.app) adresine gidin
2. GitHub ile giris yapin

### Adim 2: Yeni Proje

1. "New Project" tiklayin
2. "Deploy from GitHub repo" secin
3. Repository'yi secin

### Adim 3: Environment Variables

Railway dashboard'da:
- OPENAI_API_KEY
- TWILIO_ACCOUNT_SID
- TWILIO_AUTH_TOKEN
- vs.

### Adim 4: Domain

Railway otomatik domain verir:
```
https://gorsel-arama-bot.up.railway.app
```

---

## SECENEK 3: DIGITALOCEAN APP PLATFORM

### Adim 1: DigitalOcean Hesabi

1. [digitalocean.com](https://digitalocean.com) adresine gidin
2. Hesap olusturun ($200 kredi alabilirsiniz)

### Adim 2: App Olusturun

1. "Create" > "Apps" secin
2. GitHub repo'nuzu baglayın
3. Python app secin

### Adim 3: Environment Variables

App Settings > Environment Variables

### Adim 4: Deploy

Otomatik deploy edilecek.

---

## CHROMADB ALTERNATIFI: SUPABASE PGVECTOR

Production icin ChromaDB yerine Supabase kullanin (kalici depolama).

### Supabase Setup

1. [supabase.com](https://supabase.com) adresinde proje olusturun
2. pgvector extension'i aktive edin
3. Tablo olusturun:

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE products (
    id TEXT PRIMARY KEY,
    name TEXT,
    description TEXT,
    embedding vector(1536),
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX ON products USING ivfflat (embedding vector_cosine_ops);
```

### Python Kodu Degisikligi

```python
# src/supabase_search.py
from supabase import create_client
import os

supabase = create_client(
    os.getenv('SUPABASE_URL'),
    os.getenv('SUPABASE_KEY')
)

def search_by_embedding(embedding, top_k=3):
    result = supabase.rpc(
        'match_products',
        {
            'query_embedding': embedding,
            'match_count': top_k
        }
    ).execute()
    return result.data
```

---

## MONITORING

### Sentry (Error Tracking)

```bash
pip install sentry-sdk
```

```python
import sentry_sdk
sentry_sdk.init(dsn="https://xxx@sentry.io/xxx")
```

### Logging

```python
import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
```

---

## SSL/HTTPS

Heroku, Railway ve DigitalOcean otomatik SSL sertifikasi saglar.

Kendi sunucunuzda:
```bash
# Let's Encrypt ile
certbot --nginx -d yourdomain.com
```

---

## SCALING

### Horizontal Scaling

```bash
# Heroku
heroku ps:scale web=2

# DigitalOcean
# Dashboard'dan instance sayisini artirin
```

### Caching

```python
# Redis cache ekleyin
import redis
r = redis.Redis(host='localhost', port=6379, db=0)

def get_cached_result(key):
    cached = r.get(key)
    if cached:
        return json.loads(cached)
    return None

def set_cache(key, value, ttl=3600):
    r.setex(key, ttl, json.dumps(value))
```

---

## GUVENLIK CHECKLIST

- [ ] API anahtarlari environment variable'da
- [ ] .env dosyasi .gitignore'da
- [ ] HTTPS aktif
- [ ] Rate limiting ekli
- [ ] Input validation
- [ ] Error handling
- [ ] Logging aktif

---

## MALIYET TAHMINI (AYLIK)

| Hizmet | Ucretsiz | Baslangic | Production |
|--------|----------|-----------|------------|
| Heroku | $0 | $7 | $25+ |
| Railway | $0 | $5 | $20+ |
| DigitalOcean | - | $5 | $20+ |
| OpenAI | - | $10-50 | $100+ |
| Twilio | $0 | $5 | $20+ |
| **TOPLAM** | **$0** | **~$30** | **~$150+** |

---

## HIZLI DEPLOYMENT KOMUTLARI

```bash
# 1. Git init
git init
git add .
git commit -m "Production ready"

# 2. Heroku
heroku create gorsel-arama-bot
heroku config:set OPENAI_API_KEY=xxx TWILIO_ACCOUNT_SID=xxx TWILIO_AUTH_TOKEN=xxx
git push heroku main

# 3. Test
heroku open
heroku logs --tail
```

---

## SORUN GIDERME

### "Application Error" (Heroku)

```bash
heroku logs --tail
```

### "ModuleNotFoundError"

requirements.txt'i kontrol edin.

### "ChromaDB Error"

Production'da Supabase pgvector'e gecin.

### "Timeout"

Heroku'da request timeout 30 saniye. Uzun islemler icin background job kullanin.

---

## DESTEK

- Heroku: https://devcenter.heroku.com
- Railway: https://docs.railway.app
- DigitalOcean: https://docs.digitalocean.com

