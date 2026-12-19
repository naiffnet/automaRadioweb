from typing import Any, Dict, List

import feedparser

from .base import BaseScraper


class RSSScraper(BaseScraper):
    """Scraper genérico para feeds RSS."""

    def __init__(self, name: str, url: str, category: str, trust_score: int, session=None):
        super().__init__(session)
        self.name = name
        self.url = url
        self.category = category
        self.trust_score = trust_score

    def fetch(self) -> List[Dict[str, Any]]:
        news = []
        try:
            # Usa requests para buscar o conteúdo com os headers da sessão (evita bloqueios)
            response = self.session.get(self.url, timeout=15)
            if response.status_code != 200:
                print(f"[RSSScraper] Erro HTTP {response.status_code} em {self.name}")
                return []
            
            feed = feedparser.parse(response.text)
            for entry in feed.entries[:30]:
                title = self._clean_html(entry.get("title", ""))
                if not title: continue

                link = entry.get("link", "")
                
                # Conversão inteligente de data usando o feedparser struct_time
                from datetime import datetime
                parsed_time = entry.get("published_parsed") or entry.get("updated_parsed")
                published = ""
                if parsed_time:
                    try:
                        dt = datetime(*parsed_time[:6])
                        published = dt.isoformat()
                    except Exception:
                        pass
                if not published:
                    published = entry.get("published", entry.get("updated", ""))
                    if published:  # UOL manda a data em português ("Qui, 17 Dez 2026 18:55:00 -0200")
                        try:
                            import re
                            from email.utils import parsedate_to_datetime
                            pt = {"Fev": "Feb", "Abr": "Apr", "Mai": "May", "Ago": "Aug", "Set": "Sep",
                                  "Out": "Oct", "Dez": "Dec"}
                            en = re.sub(r"^\w+,\s*", "", published.strip())
                            en = re.sub(r"\b(" + "|".join(pt) + r")\b", lambda m: pt[m.group(1)], en)
                            dt = parsedate_to_datetime(en)
                            published = dt.astimezone().replace(tzinfo=None).isoformat()
                        except Exception:
                            pass
                    if not published:
                        published = datetime.now().isoformat()

                # Extração básica de mídia
                audio_url = ""
                image_url = ""

                enclosures = entry.get("enclosures")
                if enclosures:
                    for enc in enclosures:
                        if "audio" in enc.get("type", "").lower():
                            audio_url = enc.get("url", "")
                        elif "image" in enc.get("type", "").lower():
                            image_url = enc.get("url", "")

                media_content = entry.get("media_content")
                if media_content and not image_url:
                    image_url = media_content[0].get("url", "")

                desc_text = self._clean_html(entry.get("summary") or entry.get("description") or "")
                news.append({
                    "title": title,
                    "subtitle": self._clean_html(entry.get("subtitle", "")),
                    "description": desc_text,
                    "summary": desc_text,
                    "url": link,
                    "published": published,
                    "source": self.name,
                    "category": self.category,
                    "trust_score": self.trust_score,
                    "audio_url": audio_url,
                    "image_url": image_url
                })
        except Exception as e:
            print(f"[RSSScraper] Erro em {self.name}: {e}")
        return news
