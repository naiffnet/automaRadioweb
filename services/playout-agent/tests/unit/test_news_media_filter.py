"""Playlist de vídeos do telejornal passava como notícia (15/12/2026).

"VÍDEOS: Bom Dia Rio de terça..." com o texto "Assista aos vídeos do telejornal"
entrava no cache e podia ir ao ar. Matéria normal com vídeo junto continua.
"""

import json

from src.backend.news.rules.content_filter import clean_media_title, is_radio_news, media_reason
from src.modules.news.services.cache_service import CacheService

PLAYLIST = {
    "title": "VÍDEOS: Bom Dia Rio de terça, 15 de dezembro de 2026",
    "url": "https://g1.globo.com/rj/rio-de-janeiro/videos-bom-dia-rio/playlist/videos-bom-dia-rio-de-terca-15-de-dezembro-de-2026.ghtml",
    "summary": "Assista aos vídeos do telejornal com as notícias do Rio de Janeiro.",
    "category": "geral",
}
EDICAO = {
    "title": "VÍDEOS: Bom Dia Cidade Sul de Minas de terça-feira, 15 de dezembro de 2026",
    "url": "https://g1.globo.com/mg/sul-de-minas/edicao/2026/12/15/videos-bom-dia-cidade-sul-de-minas.ghtml",
    "summary": "Vídeos do jornal Bom Dia Cidade Sul de Minas de terça-feira.",
}
REAL_WITH_VIDEO = {
    "title": "Motorista se veste de Papai Noel e transforma ônibus em atração de Natal em Niterói; VÍDEO",
    "url": "https://g1.globo.com/rj/rio-de-janeiro/bom-dia-rio/noticia/2026/12/15/motorista-papai-noel.ghtml",
    "summary": "Um motorista de ônibus de Niterói decorou o veículo e se vestiu de Papai Noel. " * 3,
}
REAL_VIDEO_SLUG = {
    "title": "VÍDEO: você usa pouco o carro? Veja quanto paga por cada saída da garagem",
    "url": "https://g1.globo.com/carros/noticia/2026/12/15/video-voce-usa-pouco-o-carro.ghtml",
    "summary": "Deixar o carro parado na garagem também custa: seguro, IPVA e manutenção. " * 3,
}
PLAIN = {
    "title": "Vagas de emprego em Sergipe: veja 700 oportunidades para diversas áreas",
    "url": "https://g1.globo.com/se/sergipe/noticia/2026/12/15/vagas.ghtml",
    "summary": "O Sine de Sergipe divulgou 700 vagas nesta terça-feira.",
}


def test_video_playlists_and_editions_are_not_news():
    assert media_reason(PLAYLIST)
    assert media_reason(EDICAO)
    assert not is_radio_news({"title": "Galeria: fotos do Natal", "url": "https://x.com/a/b.html", "summary": "..."})
    assert not is_radio_news({"title": "Chuva no RS", "url": "https://x.com/n/1.html",
                              "summary": "Assista ao vídeo."})


def test_real_stories_stay_even_with_a_video():
    for item in (REAL_WITH_VIDEO, REAL_VIDEO_SLUG, PLAIN):
        assert is_radio_news(item), item["title"]


def test_video_mark_is_removed_from_titles():
    assert clean_media_title(REAL_WITH_VIDEO["title"]) == \
        "Motorista se veste de Papai Noel e transforma ônibus em atração de Natal em Niterói"
    assert clean_media_title(REAL_VIDEO_SLUG["title"]) == \
        "Você usa pouco o carro? Veja quanto paga por cada saída da garagem"
    assert clean_media_title(PLAIN["title"]) == PLAIN["title"]


def test_new_collection_drops_playlists(tmp_path):
    svc = CacheService(str(tmp_path / "news.json"))
    raw = [dict(PLAYLIST), dict(REAL_WITH_VIDEO, category="geral"), dict(PLAIN, category="geral")]
    svc.process_and_save(raw)
    titles = [n["title"] for n in svc.get_news("geral")]
    assert PLAYLIST["title"] not in titles
    assert "Motorista se veste de Papai Noel e transforma ônibus em atração de Natal em Niterói" in titles
    assert PLAIN["title"] in titles


def test_saved_cache_is_cleaned_on_load(tmp_path):
    path = tmp_path / "news.json"
    path.write_text(json.dumps({
        "last_update": None,
        "categories": {"geral": [dict(PLAYLIST, id="a"), dict(PLAIN, id="b")]},
        "read_history": [],
    }, ensure_ascii=False), encoding="utf-8")
    svc = CacheService(str(path))
    assert [n["id"] for n in svc.get_news("geral")] == ["b"]
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert [n["id"] for n in saved["categories"]["geral"]] == ["b"]
