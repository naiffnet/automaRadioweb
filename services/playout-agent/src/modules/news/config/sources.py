RSS_SOURCES = {
    # ══════════════════ GERAL ══════════════════
    "g1_geral": {"url": "https://g1.globo.com/dynamo/rss2.xml", "name": "G1", "category": "geral", "trust_score": 90},
    "brasil61": {"url": "https://brasil61.com/noticias/rss", "name": "Brasil 61", "category": "geral", "trust_score": 85},

    # ══════════════════ POLÍTICA / ECONOMIA ══════════════════
    "g1_politica": {"url": "https://g1.globo.com/dynamo/politica/rss2.xml", "name": "G1 Política", "category": "politica", "trust_score": 90},
    "g1_economia": {"url": "https://g1.globo.com/dynamo/economia/rss2.xml", "name": "G1 Economia", "category": "economia", "trust_score": 90},

    # ══════════════════ ESPORTES ══════════════════
    "ge_esportes": {"url": "https://ge.globo.com/rss/ge/", "name": "GE Esportes", "category": "esportes", "trust_score": 88},

    # ══════════════════ JOGOS DO DIA ⚽ ══════════════════
    # Nota: Esta categoria é alimentada prioritariamente pelo OlharDigitalScraper (Agenda)
    "ge_futebol": {"url": "https://ge.globo.com/rss/ge/futebol/", "name": "GE Futebol", "category": "esportes", "trust_score": 88},
    "ge_agenda": {"url": "https://ge.globo.com/rss/ge/agenda-do-dia/", "name": "GE Agenda do Dia", "category": "esportes", "trust_score": 88},
    "espn_brasil": {"url": "https://www.espn.com.br/espn/rss/noticias", "name": "ESPN Brasil", "category": "esportes", "trust_score": 82},

    # ══════════════════ .GOV 🏛️ ══════════════════
    "agencia_brasil": {"url": "https://agenciabrasil.ebc.com.br/rss/ultimasnoticias/feed.xml", "name": "Agência Brasil", "category": "gov", "trust_score": 95},
    "radio_gov": {"url": "https://radiogov.ebc.com.br/rss.xml", "name": "Rádio Gov", "category": "gov", "trust_score": 95},
    "planalto": {"url": "https://www.gov.br/planalto/pt-br/acompanhe-o-planalto/noticias/RSS", "name": "Planalto", "category": "gov", "trust_score": 98},
    "portal_gov": {"url": "https://www.gov.br/pt-br/noticias/RSS", "name": "Portal Gov.br", "category": "gov", "trust_score": 96},
    "senado": {"url": "https://www12.senado.leg.br/noticias/feed", "name": "Senado Federal", "category": "gov", "trust_score": 95},

    # ══════════════════ TECNOLOGIA / CIÊNCIA ══════════════════
    "g1_tecnologia": {"url": "https://g1.globo.com/dynamo/tecnologia/rss2.xml", "name": "G1 Tecnologia", "category": "tecnologia", "trust_score": 88},
    "g1_ciencia": {"url": "https://g1.globo.com/dynamo/ciencia-e-saude/rss2.xml", "name": "G1 Ciência e Saúde", "category": "ciencia", "trust_score": 90},

    # ══════════════════ ENTRETENIMENTO / CURIOSIDADES ══════════════════
    "g1_pop": {"url": "https://g1.globo.com/dynamo/pop-arte/rss2.xml", "name": "G1 Pop & Arte", "category": "entretenimento", "trust_score": 90},
    "g1_curiosidades": {"url": "https://g1.globo.com/dynamo/planeta-bizarro/rss2.xml", "name": "G1 Curiosidades", "category": "curiosidades", "trust_score": 85},

    # ══════════════════ MUNDO / INTERNACIONAL ══════════════════
    "g1_mundo": {"url": "https://g1.globo.com/dynamo/mundo/rss2.xml", "name": "G1 Mundo", "category": "internacional", "trust_score": 90},

    # ══════════════════ NATUREZA / TURISMO ══════════════════
    "g1_natureza": {"url": "https://g1.globo.com/dynamo/natureza/rss2.xml", "name": "G1 Natureza", "category": "natureza", "trust_score": 90},
    "g1_turismo": {"url": "https://g1.globo.com/dynamo/turismo-e-viagem/rss2.xml", "name": "G1 Turismo", "category": "turismo", "trust_score": 90},

    # ══════════════════ EDUCAÇÃO / LOTERIAS ══════════════════
    "g1_educacao": {"url": "https://g1.globo.com/dynamo/educacao/rss2.xml", "name": "G1 Educação", "category": "educacao", "trust_score": 90},
    "g1_loterias": {"url": "https://g1.globo.com/dynamo/loterias/rss2.xml", "name": "G1 Loterias", "category": "loterias", "trust_score": 95},

    # ══════════════════ AGRONEGÓCIO ══════════════════
    "canal_rural": {"url": "https://www.canalrural.com.br/feed/", "name": "Canal Rural", "category": "agronegocio", "trust_score": 82},
    "g1_agro": {"url": "https://g1.globo.com/dynamo/agro/rss2.xml", "name": "G1 Agro", "category": "agronegocio", "trust_score": 90},
    
    # ══════════════════ PREVISÃO DO TEMPO 🌤️ ══════════════════
    "climatempo": {"url": "https://www.climatempo.com.br/rss/noticias", "name": "Climatempo", "category": "previsao_do_tempo", "trust_score": 95},
    "g1_previsao": {"url": "https://g1.globo.com/dynamo/previsao-do-tempo/rss2.xml", "name": "G1 Previsão do Tempo", "category": "previsao_do_tempo", "trust_score": 90},
    "brasil61_tempo": {"url": "https://brasil61.com/noticias/temas/clima/rss", "name": "Brasil 61 Tempo", "category": "previsao_do_tempo", "trust_score": 85},
}

# Agência Principal (Configurações > Notícias): estas categorias saem da agência escolhida em vez do G1/GE.
# "url_sections": a agência só tem feed geral; a categoria vem da 1ª pasta do link (cnnbrasil.com.br/economia/...).
_GN = "https://news.google.com/rss/headlines/section/topic/{}?hl=pt-BR&gl=BR&ceid=BR:pt-419"
_CNN_SECTIONS = {"economia": "economia", "politica": "politica", "internacional": "internacional",
                 "esportes": "esportes", "pop": "entretenimento", "saude": "ciencia", "tecnologia": "tecnologia"}
AGENCY_FEEDS = {
    "google": {"name": "Google News", "feeds": {
        "geral": _GN.format("NATION"), "economia": _GN.format("BUSINESS"), "tecnologia": _GN.format("TECHNOLOGY"),
        "ciencia": _GN.format("SCIENCE"), "entretenimento": _GN.format("ENTERTAINMENT"),
        "internacional": _GN.format("WORLD"), "esportes": _GN.format("SPORTS")}},
    "uol": {"name": "UOL", "feeds": {
        "geral": "https://rss.uol.com.br/feed/noticias.xml", "economia": "https://rss.uol.com.br/feed/economia.xml",
        "esportes": "https://rss.uol.com.br/feed/esporte.xml", "tecnologia": "https://rss.uol.com.br/feed/tecnologia.xml",
        "entretenimento": "https://rss.uol.com.br/feed/entretenimento.xml"}},
    "cnn": {"name": "CNN Brasil", "feeds": {"geral": "https://www.cnnbrasil.com.br/feed/"},
            "url_sections": _CNN_SECTIONS,
            "covers": ("geral", "politica", "economia", "internacional", "esportes")},
    "gazeta": {"name": "Gazeta Esportiva", "feeds": {"esportes": "https://www.gazetaesportiva.com/feed/"}},
}

G1_REGIONAL_FEEDS = {
    "AC": {"url": "https://g1.globo.com/dynamo/ac/acre/rss2.xml", "name": "G1 Acre"},
    "AL": {"url": "https://g1.globo.com/dynamo/al/alagoas/rss2.xml", "name": "G1 Alagoas"},
    "AP": {"url": "https://g1.globo.com/dynamo/ap/amapa/rss2.xml", "name": "G1 Amapá"},
    "AM": {"url": "https://g1.globo.com/dynamo/am/amazonas/rss2.xml", "name": "G1 Amazonas"},
    "BA": {"url": "https://g1.globo.com/dynamo/bahia/rss2.xml", "name": "G1 Bahia"},
    "CE": {"url": "https://g1.globo.com/dynamo/ceara/rss2.xml", "name": "G1 Ceará"},
    "DF": {"url": "https://g1.globo.com/dynamo/distrito-federal/rss2.xml", "name": "G1 Distrito Federal"},
    "ES": {"url": "https://g1.globo.com/dynamo/espirito-santo/rss2.xml", "name": "G1 Espírito Santo"},
    "GO": {"url": "https://g1.globo.com/dynamo/goias/rss2.xml", "name": "G1 Goiás"},
    "MA": {"url": "https://g1.globo.com/dynamo/ma/maranhao/rss2.xml", "name": "G1 Maranhão"},
    "MT": {"url": "https://g1.globo.com/dynamo/mato-grosso/rss2.xml", "name": "G1 Mato Grosso"},
    "MS": {"url": "https://g1.globo.com/dynamo/mato-grosso-do-sul/rss2.xml", "name": "G1 Mato Grosso do Sul"},
    "MG": {"url": "https://g1.globo.com/dynamo/minas-gerais/rss2.xml", "name": "G1 Minas Gerais"},
    "PA": {"url": "https://g1.globo.com/dynamo/pa/para/rss2.xml", "name": "G1 Pará"},
    "PB": {"url": "https://g1.globo.com/dynamo/pb/paraiba/rss2.xml", "name": "G1 Paraíba"},
    "PR": {"url": "https://g1.globo.com/dynamo/pr/parana/rss2.xml", "name": "G1 Paraná"},
    "PE": {"url": "https://g1.globo.com/dynamo/pernambuco/rss2.xml", "name": "G1 Pernambuco"},
    "PI": {"url": "https://g1.globo.com/dynamo/pi/piaui/rss2.xml", "name": "G1 Piauí"},
    "RJ": {"url": "https://g1.globo.com/dynamo/rio-de-janeiro/rss2.xml", "name": "G1 Rio de Janeiro"},
    "RN": {"url": "https://g1.globo.com/dynamo/rn/rio-grande-do-norte/rss2.xml", "name": "G1 Rio Grande do Norte"},
    "RS": {"url": "https://g1.globo.com/dynamo/rs/rio-grande-do-sul/rss2.xml", "name": "G1 Rio Grande do Sul"},
    "RO": {"url": "https://g1.globo.com/dynamo/ro/rondonia/rss2.xml", "name": "G1 Rondônia"},
    "RR": {"url": "https://g1.globo.com/dynamo/rr/roraima/rss2.xml", "name": "G1 Roraima"},
    "SC": {"url": "https://g1.globo.com/dynamo/sc/santa-catarina/rss2.xml", "name": "G1 Santa Catarina"},
    "SP": {"url": "https://g1.globo.com/dynamo/sao-paulo/rss2.xml", "name": "G1 São Paulo"},
    "SE": {"url": "https://g1.globo.com/dynamo/se/sergipe/rss2.xml", "name": "G1 Sergipe"},
    "TO": {"url": "https://g1.globo.com/dynamo/to/tocantins/rss2.xml", "name": "G1 Tocantins"},
}


