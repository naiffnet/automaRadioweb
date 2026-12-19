import concurrent.futures
import threading
from typing import Any, Dict, List

from PyQt6.QtCore import QObject, pyqtSignal

from ....backend.news.rules.category_detector import detect_category
from ..scrapers.gov_scraper import GovScraper
from ..scrapers.olhar_digital_scraper import OlharDigitalScraper
from ..scrapers.rss_scraper import RSSScraper
from .cache_service import CacheService


class ScraperService(QObject):
    """Coordena a execução de todos os scrapers e envia dados para o CacheService."""

    updateStarted = pyqtSignal()
    updateFinished = pyqtSignal()
    newsUpdated = pyqtSignal()

    def __init__(self, cache_service: CacheService, context: Any = None):
        super().__init__()
        self.cache = cache_service
        self.context = context
        self._session = None
        self._running = False

    def start_update(self, clear_first: bool = False):
        """Inicia atualização usando fontes configuradas em sources.py."""
        from ..config.sources import G1_REGIONAL_FEEDS, RSS_SOURCES
        
        sources = RSS_SOURCES.copy()
        
        # Injeta feed regional se disponível no contexto
        if self.context:
            get_setting = self.context.get_service("settings.get")
            if get_setting:
                state = get_setting("userState", "PR")
                if state in G1_REGIONAL_FEEDS:
                    reg_cfg = G1_REGIONAL_FEEDS[state]
                    sources[f"g1_{state.lower()}"] = {
                        "url": reg_cfg["url"],
                        "name": reg_cfg["name"],
                        "category": "geral",
                        "trust_score": 95
                    }
                    print(f"[ScraperService] Injetando feed regional: {reg_cfg['name']} ({state})")

                # Agência Principal (Google/UOL/CNN/Gazeta): as categorias que ela cobre saem dela, não do G1/GE
                from ..config.sources import AGENCY_FEEDS
                agency = AGENCY_FEEDS.get(get_setting("newsHourSource", "") or "")
                if agency:
                    covers = agency.get("covers", tuple(agency["feeds"]))
                    sources = {k: v for k, v in sources.items()
                               if not (v["category"] in covers and v["name"].startswith(("G1", "GE")))}
                    for cat, url in agency["feeds"].items():
                        sources[f"ag_{cat}"] = {"url": url, "name": agency["name"], "category": cat,
                                                "trust_score": 88, "url_sections": agency.get("url_sections")}
                    print(f"[ScraperService] Agência principal: {agency['name']}")

                # Portal personalizado (gratuito): Google News RSS da cidade cadastrada e dos times da rádio
                from urllib.parse import quote
                gn = "https://news.google.com/rss/search?q={}&hl=pt-BR&gl=BR&ceid=BR:pt-419"
                city = (get_setting("weatherCity", "") or "").strip()
                if city:
                    sources["gn_cidade"] = {"url": gn.format(quote(f'"{city}" {state}')),
                                            "name": f"Google News · {city}", "category": "regional", "trust_score": 85}
                teams = [t.strip() for t in (get_setting("newsTeams", "") or "").split(",") if t.strip()]
                for i, team in enumerate(teams[:6]):
                    sources[f"gn_time_{i}"] = {"url": gn.format(quote(f'"{team}" futebol')),
                                               "name": f"Google News · {team}", "category": "times", "trust_score": 85}

        # Cidade e times primeiro na fila: aparecem na aba em segundos, antes das fontes lentas
        sources = dict(sorted(sources.items(), key=lambda kv: kv[1].get("category") not in ("regional", "times")))
        self.update_all(sources, clear_first=clear_first)

    def update_all(self, sources_config: Dict[str, Dict], clear_first: bool = False):
        """Executa todos os scrapers configurados."""
        if self._running: return
        self._running = True
        self.updateStarted.emit()

        def worker():
            try:
                import requests
                self._session = requests.Session()
                self._session.headers.update({
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) MediaPlayout/1.0'
                })
                
                all_raw = []
                lock = threading.Lock()
                
                print(f"[ScraperService] Sessão iniciada com User-Agent: {self._session.headers.get('User-Agent')}")

                # 1. Coleta Paralela em PROCESSOS separados: o parse de HTML/RSS não disputa mais
                #    o GIL com a interface e o play (em threads travava a UI até ~0,8 s por vez).
                total_sources = len(sources_config)
                print(f"[ScraperService] Iniciando coleta paralela de {total_sources} fontes...")

                with concurrent.futures.ProcessPoolExecutor(max_workers=3) as executor:
                    futs = {executor.submit(collect_source, cf): cf for cf in sources_config.values()}
                    for fut in concurrent.futures.as_completed(futs):
                        cfg = futs[fut]
                        try:
                            news_list = fut.result()
                        except Exception as e:
                            print(f"[ScraperService] Fonte {cfg.get('name')} falhou: {e}")
                            continue
                        all_raw.extend(news_list)
                        # Cidade/times: grava na hora, sem esperar as fontes lentas (deep scrape G1/Gov)
                        if cfg.get("category") in ("regional", "times") and news_list:
                            self.cache.process_and_save(list(news_list))
                            self.newsUpdated.emit()
                        print(f"[ScraperService] OK: {cfg['name']} ({len(news_list)} notícias)")

                # 2. Olhar Digital (Se necessário em paralelo também, mas aqui mantemos simples)
                try:
                    od = OlharDigitalScraper(self._session)
                    od_news = od.fetch()
                    all_raw.extend(od_news)
                    print(f"[ScraperService] OK: Olhar Digital ({len(od_news)} notícias)")
                except Exception as e:
                    print(f"[ScraperService] Olhar Digital falhou: {e}")

                # Processa e Salva
                if all_raw:
                    print(f"[ScraperService] Processando {len(all_raw)} notícias coletadas...")
                    self.cache.process_and_save(all_raw, clear_first=clear_first)
                    self.newsUpdated.emit()
                    print("[ScraperService] SUCESSO: Cache atualizado.")
                else:
                    print("[ScraperService] FALHA: Nenhuma notícia coletada.")
            finally:
                self._running = False
                self.updateFinished.emit()

        threading.Thread(target=worker, daemon=True).start()

def collect_source(cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Coleta UMA fonte (RSS + leitura completa limitada + categoria). Roda em processo separado."""
    import requests
    session = requests.Session()
    session.headers.update({'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) MediaPlayout/1.0'})
    limit = 60 if cfg.get("category") == "gov" else 30
    news_list = RSSScraper(cfg["name"], cfg["url"], cfg["category"], cfg["trust_score"], session).fetch()[:limit]
    sections = cfg.get("url_sections")
    if sections:  # feed geral único (CNN): categoria pela 1ª pasta do link
        for item in news_list:
            parts = (item.get("url") or "").split("/")
            item["category"] = sections.get(parts[3] if len(parts) > 3 else "", cfg["category"])
    try:
        if "G1" in cfg["name"]:
            from ..scrapers.g1_scraper import G1Scraper
            g1 = G1Scraper(cfg["name"], cfg["url"], cfg["category"], cfg["trust_score"], session)
            for item in news_list[:3]:
                content = g1.fetch_deep_content(item["url"])
                if content: item["summary"] = content
        elif "Brasil 61" in cfg["name"]:
            from ..scrapers.brasil61_scraper import Brasil61Scraper
            b61 = Brasil61Scraper(session)
            for item in news_list[:5]:
                data = b61.fetch_deep_data(item["url"])
                if data["content"]: item["summary"] = data["content"]
                if data["audio_url"]: item["audio_url"] = data["audio_url"]
        elif cfg.get("category") == "gov" or "Agência Brasil" in cfg["name"] or "Rádio Gov" in cfg["name"]:
            gov = GovScraper(session)
            for item in news_list[:5]:
                audio = gov.fetch_deep_audio(item["url"])
                if audio: item["audio_url"] = audio
    except Exception as e:
        print(f"[ScraperService] Leitura completa falhou ({cfg['name']}): {e}")
    for item in news_list:
        orig_cat = item.get("category", "geral")
        # "Previsão do Tempo" detectada sempre ganha; senão respeita a categoria da fonte
        if detect_category(item["title"], item.get("summary", ""), orig_cat) == "previsao_do_tempo":
            item["category"] = "previsao_do_tempo"
        else:
            item["category"] = orig_cat
    return news_list
