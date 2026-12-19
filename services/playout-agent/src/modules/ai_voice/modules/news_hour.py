"""
═══════════════════════════════════════════════════════════════════════════════
                    NEWS HOUR - Hora da Notícia
═══════════════════════════════════════════════════════════════════════════════

Módulo que busca notícias de fontes RSS e gera locução automática.
"""

import asyncio
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional

import aiohttp
from PyQt6.QtCore import QObject, pyqtProperty, pyqtSignal, pyqtSlot


@dataclass
class NewsItem:
    """Item de notícia"""
    title: str
    description: str
    source: str
    category: str = ""
    published: Optional[datetime] = None
    link: str = ""


@dataclass
class NewsConfig:
    """Configuração do News Hour"""
    enabled: bool = True
    voice_id: str = "locutor1"
    max_news: int = 5
    categories: List[str] = field(default_factory=lambda: ["geral"])
    sources: List[str] = field(default_factory=lambda: ["g1"])
    schedule: List[str] = field(default_factory=lambda: ["07:00", "12:00", "19:00"])


class NewsHour(QObject):
    """
    Busca e processa notícias para locução.
    
    Fontes suportadas:
    - G1 (Globo)
    - UOL
    - Folha
    - RSS customizado
    """

    # Signals
    newsReady = pyqtSignal(list)      # Lista de notícias
    scriptReady = pyqtSignal(str)     # Script de locução
    errorOccurred = pyqtSignal(str)   # Erro

    # Fontes RSS pré-configuradas
    RSS_SOURCES = {
        "g1": {
            "name": "G1",
            "url": "https://g1.globo.com/rss/g1/",
            "categories": {
                "geral": "",
                "brasil": "brasil/",
                "mundo": "mundo/",
                "economia": "economia/",
                "tecnologia": "tecnologia/",
                "ciencia": "ciencia-e-saude/",
                "esportes": "https://ge.globo.com/rss/",
            }
        },
        "uol": {
            "name": "UOL",
            "url": "https://rss.uol.com.br/feed/noticias.xml",
            "categories": {
                "geral": "",
            }
        },
        "folha": {
            "name": "Folha",
            "url": "https://feeds.folha.uol.com.br/",
            "categories": {
                "geral": "emcimadahora/rss091.xml",
                "brasil": "poder/rss091.xml",
                "mundo": "mundo/rss091.xml",
                "economia": "mercado/rss091.xml",
            }
        },
        "gazeta": {
            "name": "Gazeta Esportiva",
            "url": "https://www.gazetaesportiva.com/feed/",
            "categories": {
                "geral": "",
            }
        },
        "google": {
            "name": "Google News",
            "url": "https://news.google.com/rss?hl=pt-BR&gl=BR&ceid=BR:pt-419",
            "categories": {
                "geral": "",
            }
        }
    }

    # Templates de locução
    @property
    def INTRO_TEMPLATES(self):
        station_name = self.settings.get("stationName", "MediaPlayout") if self.settings else "MediaPlayout"
        return [
            f"São {{hora}} e estas são as principais notícias na {station_name}:",
            "Atualizando você com as notícias mais importantes:",
            f"Confira agora as manchetes do momento na {station_name}:",
            "Hora de se informar! Veja as notícias:",
        ]

    NEWS_TEMPLATES = [
        "{title}.",
        "{title}. {description}",
    ]

    @property
    def OUTRO_TEMPLATES(self):
        station_name = self.settings.get("stationName", "MediaPlayout") if self.settings else "MediaPlayout"
        return [
            f"Estas foram as principais notícias na {station_name}. Voltamos com mais informações em breve.",
            "Continue ligado para mais atualizações ao longo do dia.",
            "Mantenha-se informado. Em breve, mais notícias.",
        ]

    def __init__(self, settings_svc=None, news_cache=None, parent: Optional[QObject] = None):
        super().__init__(parent)
        self.settings = settings_svc
        self.news_cache = news_cache
        self._config = NewsConfig()
        
        # Carrega configurações iniciais
        if self.settings:
            self._config.enabled = self.settings.get("newsHourEnabled", True)
            self._config.voice_id = self.settings.get("newsHourVoice", "locutor1")
            self._config.max_news = self.settings.get("newsHourMaxNews", 5)
            self._config.sources = self.settings.get("newsHourSources", ["g1"])
            self._config.categories = self.settings.get("newsHourCategories", ["geral"])
            self._config.schedule = self.settings.get("newsHourSchedule", ["07:00", "12:00", "19:00"])

        self._news_cache_items: List[NewsItem] = []
        self._last_fetch: Optional[datetime] = None

        print("[NewsHour] Inicializado")

    @pyqtProperty(bool, notify=newsReady)
    def enabled(self) -> bool:
        return self._config.enabled

    @enabled.setter
    def enabled(self, value: bool) -> None:
        self._config.enabled = value

    @pyqtProperty(str)
    def voiceId(self) -> str:
        return self._config.voice_id

    @voiceId.setter
    def voiceId(self, value: str) -> None:
        self._config.voice_id = value

    @pyqtSlot(result=list)
    def getSources(self) -> List[str]:
        """Retorna fontes disponíveis"""
        return list(self.RSS_SOURCES.keys())

    @pyqtSlot(str, result=list)
    def getCategories(self, source: str) -> List[str]:
        """Retorna categorias de uma fonte"""
        if source in self.RSS_SOURCES:
            return list(self.RSS_SOURCES[source]["categories"].keys())
        return ["geral"]

    async def _fetch_rss(self, url: str) -> List[NewsItem]:
        """Busca notícias de um feed RSS"""
        news_items = []

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=10) as response:
                    if response.status == 200:
                        content = await response.text()
                        root = ET.fromstring(content)

                        # Parse RSS 2.0
                        for item in root.findall(".//item")[:10]:
                            title = item.find("title")
                            desc = item.find("description")
                            link = item.find("link")
                            pub_date = item.find("pubDate")

                            news_items.append(NewsItem(
                                title=title.text if title is not None else "",
                                description=self._clean_html(desc.text) if desc is not None else "",
                                source=url,
                                link=link.text if link is not None else "",
                            ))
        except Exception as e:
            print(f"[NewsHour] Erro ao buscar RSS {url}: {e}")

        return news_items

    def _clean_html(self, text: str) -> str:
        """Remove tags HTML do texto"""
        if not text:
            return ""

        import re
        # Remove tags HTML
        clean = re.sub(r'<[^>]+>', '', text)
        # Remove entidades HTML
        clean = clean.replace('&nbsp;', ' ')
        clean = clean.replace('&amp;', 'e')
        clean = clean.replace('&quot;', '"')
        clean = clean.replace('&#39;', "'")
        # Remove espaços extras
        clean = ' '.join(clean.split())
        return clean[:1200]  # Limita tamanho para aprox 1.5 min de leitura

    @pyqtSlot(str, str)
    def fetchNews(self, source: str = "g1", category: str = "geral") -> None:
        """Busca notícias de forma assíncrona"""

        async def _fetch():
            try:
                source_config = self.RSS_SOURCES.get(source, self.RSS_SOURCES["g1"])
                base_url = source_config["url"]
                cat_path = source_config["categories"].get(category, "")

                # Monta URL completa
                if cat_path.startswith("http"):
                    url = cat_path
                else:
                    url = base_url + cat_path

                print(f"[NewsHour] Buscando notícias de: {url}")

                items = await self._fetch_rss(url)

                if items:
                    self._news_cache_items = items[:self._config.max_news]
                    self._last_fetch = datetime.now()
                    self.newsReady.emit([{
                        "title": n.title,
                        "description": n.description,
                        "source": source_config["name"],
                    } for n in self._news_cache_items])
                else:
                    self.errorOccurred.emit("Nenhuma notícia encontrada")

            except Exception as e:
                self.errorOccurred.emit(f"Erro: {str(e)}")

        # Executa asyncio
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        loop.run_until_complete(_fetch())

    @pyqtSlot(result=str)
    def generateScript(self) -> str:
        """Gera script de locução para as notícias em cache ("" quando não há nenhuma)."""
        import random

        # Notícias
        news_texts = []

        # Se tivermos o NewsCacheService, usamos as notícias de lá para melhor qualidade
        if self.news_cache:
            # Busca as notícias do cache (já reconstruídas com começo, meio e fim)
            with self.news_cache._lock:
                cache_news = self.news_cache._cache.get("categories", {}).get("geral", [])
                # Pega as top X notícias com conteúdo relevante
                high_quality = [n for n in cache_news if len(n.get("summary", "")) > 300]

                for news in high_quality[:self._config.max_news]:
                    title = news.get("title", "")
                    # O 'summary' no NewsCacheService já é a reconciliação começo/meio/fim
                    content = news.get("summary", "")

                    # Monta o texto para o locutor
                    text = f"{title}. {content}"
                    news_texts.append(text)

        # Fallback para o cache interno do módulo se o NewsCacheService falhar/não tiver itens
        if not news_texts:
            for i, news in enumerate(self._news_cache_items, 1):
                # Usa descrição completa se disponível (ajustado para limite maior de 1200)
                if len(news.description) > 50:
                    text = f"{news.title}. {news.description[:1200]}"
                else:
                    text = news.title
                news_texts.append(text)

        if not news_texts:
            return ""

        # Intro com a hora atual
        intro = random.choice(self.INTRO_TEMPLATES).format(hora=datetime.now().strftime("%H:%M"))

        # Outro
        outro = random.choice(self.OUTRO_TEMPLATES)

        # Monta script completo
        script = intro + "\n\n"
        for i, text in enumerate(news_texts, 1):
            script += f"{i}. {text}\n\n"
        script += outro

        # Normalização final para TTS (se o cache estiver disponível)
        if self.news_cache:
            script = self.news_cache._normalize_for_tts(script)

        self.scriptReady.emit(script)
        return script

    @pyqtSlot(str, str, result=str)
    def getNewsScript(self, source: str = "g1", category: str = "geral") -> str:
        """Busca notícias e gera script (síncrono)"""
        self.fetchNews(source, category)
        return self.generateScript()

    @pyqtSlot(result=dict)
    def getConfig(self) -> dict:
        """Retorna configuração atual"""
        return {
            "enabled": self._config.enabled,
            "voice_id": self._config.voice_id,
            "max_news": self._config.max_news,
            "sources": self._config.sources,
            "categories": self._config.categories,
            "schedule": self._config.schedule,
        }

    @pyqtSlot(dict)
    def setConfig(self, config: dict) -> None:
        """Define configuração"""
        if "enabled" in config:
            self._config.enabled = config["enabled"]
        if "voice_id" in config:
            self._config.voice_id = config["voice_id"]
        if "max_news" in config:
            self._config.max_news = max(1, min(10, config["max_news"]))
        if "sources" in config:
            self._config.sources = config["sources"]
        if "categories" in config:
            self._config.categories = config["categories"]
        if "schedule" in config:
            self._config.schedule = config["schedule"]
