"""Como a previsão aparece na barra de operação (ícone e textos curtos).

A condição vem do código WMO do Open-Meteo; quando a previsão veio do
wttr.in (outro tipo de código), ela é deduzida da descrição em texto.
"""

CONDITIONS = ("clear", "partly", "cloudy", "fog", "drizzle", "rain", "snow", "storm", "unknown")

_WIND_SHORT = {
    "norte": "N", "nordeste": "NE", "leste": "L", "sudeste": "SE",
    "sul": "S", "sudoeste": "SO", "oeste": "O", "noroeste": "NO",
}


def condition_from_wmo(code) -> str:
    try:
        code = int(code)
    except (TypeError, ValueError):
        return "unknown"
    if code in (0, 1):
        return "clear"
    if code == 2:
        return "partly"
    if code == 3:
        return "cloudy"
    if code in (45, 48):
        return "fog"
    if 51 <= code <= 57:
        return "drizzle"
    if 61 <= code <= 67 or 80 <= code <= 82:
        return "rain"
    if 71 <= code <= 77 or code in (85, 86):
        return "snow"
    if 95 <= code <= 99:
        return "storm"
    return "unknown"


def condition_from_text(description) -> str:
    d = str(description or "").lower()
    if not d:
        return "unknown"
    if "trovoada" in d or "tempestade" in d or "thunder" in d:
        return "storm"
    if "neve" in d or "snow" in d or "granizo" in d:
        return "snow"
    if "chuvisco" in d or "garoa" in d or "drizzle" in d:
        return "drizzle"
    if "chuva" in d or "rain" in d or "shower" in d or "pancada" in d:
        return "rain"
    if "neblina" in d or "nevoeiro" in d or "fog" in d or "mist" in d or "névoa" in d:
        return "fog"
    if "parcial" in d or "partly" in d or "poucas nuvens" in d:
        return "partly"
    if "nublado" in d or "encoberto" in d or "cloud" in d or "overcast" in d:
        return "cloudy"
    if "limpo" in d or "sol" in d or "clear" in d or "sunny" in d:
        return "clear"
    return "unknown"


def wind_short(direction) -> str:
    """'Nordeste' -> 'NE'; siglas do wttr.in ('NNE') ficam como vieram."""
    text = str(direction or "").strip()
    if not text:
        return ""
    return _WIND_SHORT.get(text.lower(), text.upper() if len(text) <= 3 else "")
