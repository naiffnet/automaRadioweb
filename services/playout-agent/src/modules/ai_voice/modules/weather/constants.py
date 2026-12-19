"""
Constantes e Mapas para o Módulo de Clima.
"""

# URLs das APIs
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_GEOCODING = "https://geocoding-api.open-meteo.com/v1/search"
OPENWEATHERMAP_URL = "https://api.openweathermap.org/data/2.5/weather"

# Mapeamento WMO Weather Code → Descrição + Ícone
WMO_CODES = {
    0: ("Céu limpo", "☀️", "clear"),
    1: ("Predominantemente limpo", "🌤️", "partly_cloudy"),
    2: ("Parcialmente nublado", "⛅", "cloudy"),
    3: ("Nublado", "☁️", "overcast"),
    45: ("Névoa", "🌫️", "fog"),
    48: ("Névoa com geada", "🌫️", "fog"),
    51: ("Chuvisco leve", "🌦️", "drizzle"),
    53: ("Chuvisco moderado", "🌦️", "drizzle"),
    55: ("Chuvisco forte", "🌧️", "drizzle"),
    56: ("Chuvisco congelante leve", "🌧️", "freezing_drizzle"),
    57: ("Chuvisco congelante forte", "🌧️", "freezing_drizzle"),
    61: ("Chuva leve", "🌧️", "rain"),
    63: ("Chuva moderada", "🌧️", "rain"),
    65: ("Chuva forte", "🌧️", "heavy_rain"),
    66: ("Chuva congelante leve", "🌧️", "freezing_rain"),
    67: ("Chuva congelante forte", "🌧️", "freezing_rain"),
    71: ("Neve leve", "🌨️", "snow"),
    73: ("Neve moderada", "🌨️", "snow"),
    75: ("Neve forte", "❄️", "heavy_snow"),
    77: ("Granizo", "🌨️", "sleet"),
    80: ("Pancadas de chuva leves", "🌦️", "showers"),
    81: ("Pancadas de chuva moderadas", "🌧️", "showers"),
    82: ("Pancadas de chuva fortes", "⛈️", "heavy_showers"),
    85: ("Pancadas de neve leves", "🌨️", "snow_showers"),
    86: ("Pancadas de neve fortes", "❄️", "heavy_snow_showers"),
    95: ("Tempestade", "⛈️", "thunderstorm"),
    96: ("Tempestade com granizo leve", "⛈️", "thunderstorm_hail"),
    99: ("Tempestade com granizo forte", "⛈️", "thunderstorm_hail"),
}

# Emojis para noite
NIGHT_EMOJIS = {
    0: "🌙",   # Céu limpo
    1: "🌙",   # Predominantemente limpo
    2: "☁️",   # Parcialmente nublado
    51: "🌧️",  # Chuvisco (remove sol)
    80: "🌧️",  # Pancadas de chuva (remove sol)
}

# Direções do vento
WIND_DIRECTIONS = {
    (0, 22.5): "Norte",
    (22.5, 67.5): "Nordeste",
    (67.5, 112.5): "Leste",
    (112.5, 157.5): "Sudeste",
    (129, 202.5): "Sul",
    (202.5, 247.5): "Sudoeste",
    (247.5, 292.5): "Oeste",
    (292.5, 337.5): "Noroeste",
    (337.5, 360): "Norte",
}

# Templates de locução naturais
TEMPLATES = [
    """E aí, como tá o tempo em {city}?
Neste momento, {temp} graus, {description}.
A sensação térmica tá em {feels_like} graus.
Hoje a máxima chega a {temp_max} e a mínima fica em {temp_min} graus.
Umidade em {humidity}%. {wind_info}""",

    """Previsão do tempo pra {city}!
Agora são {temp} graus, com {description}.
Máxima de {temp_max} e mínima de {temp_min} graus hoje.
{wind_info}""",

    """Olha o tempo em {city}! {temp} graus agora, {description}.
Sensação de {feels_like} graus.
Temperatura vai variar entre {temp_min} e {temp_max} graus.
Umidade do ar em {humidity}%.""",

    """E o tempo? Em {city} temos {temp} graus neste momento.
{description}. A máxima hoje é de {temp_max} graus.
{wind_info}""",
]

# Cidades brasileiras comuns (lat, lon)
BRAZILIAN_CITIES = {
    "são paulo": (-23.5505, -46.6333),
    "rio de janeiro": (-22.9068, -43.1729),
    "brasília": (-15.7801, -47.9292),
    "belo horizonte": (-19.9167, -43.9345),
    "salvador": (-12.9714, -38.5014),
    "fortaleza": (-3.7172, -38.5433),
    "curitiba": (-25.4284, -49.2733),
    "recife": (-8.0476, -34.8770),
    "porto alegre": (-30.0346, -51.2177),
    "manaus": (-3.1190, -60.0217),
    "goiânia": (-16.6869, -49.2648),
    "campinas": (-22.9099, -47.0626),
}
