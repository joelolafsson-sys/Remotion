# Remotion
Animations í síma

---

## YouTube Research Tool

CLI tól til að rannsaka YouTube - leita að myndböndum, greina rásir, fá tölfræði og trending myndböndin.

### Uppsetning

**1. Fáðu YouTube Data API v3 lykil**

- Farðu á [Google Cloud Console](https://console.cloud.google.com/)
- Búðu til nýtt project (eða notaðu fyrirliggjandi)
- Virkjaðu **YouTube Data API v3**
- Búðu til API lykil undir "Credentials"

**2. Settu upp Python umhverfi**

```bash
python -m venv .venv
source .venv/bin/activate   # Linux/Mac
# eða
.venv\Scripts\activate      # Windows

pip install -r requirements.txt
```

**3. Stilltu API lykil**

```bash
cp .env.example .env
# Breyttu .env og settu inn þinn lykil:
# YOUTUBE_API_KEY=þín_lykill_hér
```

---

### Notkun

#### Leita að myndböndum

```bash
python youtube_research.py search "leitarorð"
python youtube_research.py search "íslenska tónlist" --order date --max 5
python youtube_research.py search "python tutorial" --order viewCount --max 20
```

**`--order`** valkostur: `relevance` | `date` | `viewCount` | `rating` | `title`

---

#### Greina rás

```bash
python youtube_research.py channel UCxxxxxxxxxxxxxxxxxxxxxx
python youtube_research.py channel @channelhandle
python youtube_research.py channel @mkbhd --videos 20
```

Sýnir áskrifendur, heildaráhorf, fjölda myndbanda og nýjustu myndböndin.

---

#### Tölfræði um eitt myndband

```bash
python youtube_research.py video dQw4w9WgXcQ
```

Sýnir áhorf, likes, athugasemdir, lengd, tags og lýsingu.

---

#### Trending myndböndin

```bash
python youtube_research.py trending
python youtube_research.py trending --region US
python youtube_research.py trending --region IS --category 10 --max 20
```

**Flokkar (`--category`):**
| Kóði | Flokkur |
|------|---------|
| 0 | Allt |
| 10 | Tónlist |
| 20 | Leikir |
| 22 | Blog |
| 23 | Gaman/Comedy |
| 24 | Skemmtun |
| 25 | Fréttir |
| 27 | Menntun |
| 28 | Vísindi/Tækni |

---

#### Bera saman myndböndin

```bash
python youtube_research.py compare VIDEO_ID_1 VIDEO_ID_2 VIDEO_ID_3
```

Sýnir hlið-við-hlið samanburð á áhorfi, likes, lengd o.fl.

---

### Skipanir

| Skipun | Lýsing |
|--------|--------|
| `search` | Leita að myndböndum |
| `channel` | Greina rás |
| `video` | Tölfræði um eitt myndband |
| `trending` | Trending myndböndin |
| `compare` | Bera saman mörg myndböndin |

```bash
python youtube_research.py --help
python youtube_research.py search --help
```
