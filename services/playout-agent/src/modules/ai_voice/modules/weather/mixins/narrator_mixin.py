import random
from datetime import datetime

from ..constants import TEMPLATES


class WeatherNarratorMixin:
    """Mixin para geração de scripts de narração em linguagem natural."""

    def generateScript(self) -> str:
        """Gera script de locução para a previsão em cache."""
        if not hasattr(self, '_weather_cache') or not self._weather_cache:
            return ""

        data = self._weather_cache
        wind_info = self._get_natural_wind_info(data.wind_speed, data.wind_direction)
        template = random.choice(TEMPLATES)

        script = template.format(
            city=data.city,
            temp=data.temp,
            temp_min=data.temp_min,
            temp_max=data.temp_max,
            feels_like=data.feels_like,
            humidity=data.humidity,
            description=data.description,
            wind_info=wind_info,
        )

        if hasattr(self, 'scriptReady'):
            self.scriptReady.emit(script)
        return script

    def _get_natural_wind_info(self, speed: float, direction: str) -> str:
        if speed > 20:
            return random.choice([
                f"Ventando forte hoje, {speed} km/h do {direction}!",
                f"Muito vento por aí, {speed} km/h!",
            ])
        elif speed > 10:
            return random.choice([
                f"Vento moderado de {direction}, {speed} km/h.",
                f"Ventinho de {speed} km/h.",
            ])
        elif speed > 5:
            return random.choice([
                f"Vento leve do {direction}.",
                "Brisa suave por aí.",
            ])
        return random.choice(["Vento calmo.", "Ar parado, sem muito vento.", ""])

    def getManualWeatherScript(self) -> str:
        """Gera roteiro de previsão do tempo com linguagem natural e variada."""
        if not hasattr(self, '_weather_cache') or not self._weather_cache:
            if hasattr(self, 'fetchWeather'): self.fetchWeather()

        if not hasattr(self, '_weather_cache') or not self._weather_cache:
            return "Aqui na sua rádio, a previsão do tempo. No momento estamos atualizando as informações. Continue ligado!"

        data = self._weather_cache
        now = datetime.now()
        is_night = (not getattr(data, "is_day", True)) or (now.hour < 6 or now.hour >= 18)
        hora_texto = self._format_hour_natural(now.hour, now.minute)
        descricao_natural = self._get_natural_description(data.description.lower(), data.temp, is_night=is_night)
        saudacao = self._get_contextual_greeting(now.hour)

        station_name = self.settings.get("stationName", "MediaPlayout") if hasattr(self, 'settings') and self.settings else "MediaPlayout"
        if is_night:
            closing = random.choice([
                "É a sua rádio preferida, sempre com você nesta noite!",
                "Fique ligado, a melhor música continua aqui na nossa programação!",
                "Tenha uma ótima noite na nossa sintonia!",
                f"{station_name} FM, a rádio que toca o seu coração! Seguimos juntos!",
                "A gente se fala a qualquer momento com mais informações. Curta o som!",
                f"{station_name}, a sua companhia de todas as horas!",
            ])
        else:
            closing = random.choice([
                "É a sua rádio preferida, sempre com você! Vamos com tudo!",
                "Fique ligado, a melhor música continua aqui na nossa programação!",
                "Tenha um dia sensacional, aqui na nossa rádio!",
                f"{station_name} FM, a rádio que toca o seu coração! Seguimos juntos!",
                "A gente se fala a qualquer momento com mais informações. Curta o som!",
                f"É show de rádio, é {station_name}! Vamos nessa!",
                "Mantenha a sintonia, o melhor do dia está só começando!",
                f"{station_name}, a sua companhia de todas as horas!"
            ])

        extra_info = ""
        if data.humidity > 70:
            extra_info = f" A umidade tá alta, em {data.humidity}%, o ar tá bem carregado."
        elif data.humidity < 30:
            extra_info = f" Atenção que a umidade tá baixa, apenas {data.humidity}%. Beba bastante água!"

        if data.wind_speed > 25:
            extra_info += f" E ó, tempo ventoso por aqui, rajadas de {data.wind_speed} quilômetros por hora."

        if is_night:
            templates = [
                f"Direto da central de informações, a previsão pra {data.city}! Às {hora_texto}, os termômetros marcam {data.temp} graus. {descricao_natural}{extra_info} A mínima prevista é de {data.temp_min} graus. {closing}",
                f"Previsão do tempo! Em {data.city}, nesta hora, temos {data.temp} graus. {descricao_natural}{extra_info} Mínima de {data.temp_min} e máxima de {data.temp_max} graus. {closing}",
                f"{saudacao} A previsão pra {data.city}: são {hora_texto}, e a temperatura está na casa dos {data.temp} graus. {descricao_natural}{extra_info} {closing}",
                f"E o tempo em {data.city}? Temos {data.temp} graus, marcando {hora_texto} no relógio. {descricao_natural}{extra_info} {closing}",
            ]
        else:
            templates = [
                f"Direto da central de informações, a previsão pra {data.city}! Às {hora_texto}, os termômetros marcam {data.temp} graus. {descricao_natural}{extra_info} A máxima pra hoje chega aos {data.temp_max} graus. {closing}",
                f"Previsão do tempo! Em {data.city}, nesta hora, temos {data.temp} graus. {descricao_natural}{extra_info} Mínima de {data.temp_min} e máxima de {data.temp_max} graus. {closing}",
                f"{saudacao} A previsão pra {data.city}: são {hora_texto}, e a temperatura está na casa dos {data.temp} graus. {descricao_natural}{extra_info} Fique atento ao longo do dia! {closing}",
                f"Olha a previsão do tempo aí! {data.city}, {hora_texto}: {data.temp} graus neste instante. {descricao_natural}{extra_info} Prepare-se, que a máxima prevista é de {data.temp_max} graus. {closing}",
                f"E o tempo em {data.city}? Temos {data.temp} graus, marcando {hora_texto} no relógio. {descricao_natural}{extra_info} O dia promete! {closing}",
            ]

        script = random.choice(templates)
        if hasattr(self, 'scriptReady'):
            self.scriptReady.emit(script)
        return script

    def _format_hour_natural(self, hora, minuto) -> str:
        if minuto == 0: return f"{hora} horas"
        if minuto == 30: return f"{hora} e meia"
        if minuto == 15: return f"{hora} e quinze"
        if minuto == 45: return f"{hora} e quarenta e cinco"
        return f"{hora} horas e {minuto} minutos"  # "21 e 18" soava como máxima e mínima

    def _get_contextual_greeting(self, hora) -> str:
        if 5 <= hora < 12: return random.choice(["Bom dia!", "Uma ótima manhã pra você!"])
        if 12 <= hora < 18: return random.choice(["Boa tarde!", "Uma excelente tarde!"])
        return random.choice(["Boa noite!", "Uma ótima noite pra você!"])

    def _get_natural_description(self, desc: str, temp: float, is_night: bool = False) -> str:
        if "limpo" in desc or "clear" in desc:
            if is_night:
                return random.choice([
                    "Noite de céu limpo e estrelado por aqui!",
                    "Céu aberto nesta noite, clima super agradável!",
                    "Tempo firme e céu limpo nesta noite!",
                ])
            return random.choice([
                "O céu tá limpinho, maravilhoso pra curtir o dia!",
                "Sol dominando o céu e brilhando forte por aqui!",
                "Céu aberto e muito bonito, aproveite cada momento!",
                "Um dia lindo com céu limpo e sol radiante!",
                "Tempo firme e ensolarado, do jeitinho que a gente gosta!",
            ])
        elif "parcialmente" in desc or "partly" in desc:
            if is_night:
                return random.choice([
                    "Noite parcialmente nublada, com algumas nuvens no céu.",
                    "Algumas nuvens passando pelo céu nesta noite.",
                    "Tempo parcialmente nublado nesta noite.",
                ])
            return random.choice(["Sol entre nuvens.", "Algumas nuvens no céu, mas com sol.", "Tempo parcialmente nublado.", "Nuvens e sol se revezando."])
        elif "nublado" in desc or "cloudy" in desc:
            if is_night:
                return random.choice([
                    "Noite com céu encoberto por muitas nuvens.",
                    "Muitas nuvens fechando o céu nesta noite.",
                    "Tempo nublado nesta noite.",
                ])
            return random.choice([
                "Céu encoberto por muitas nuvens.",
                "As nuvens dominam o horizonte, o sol tá meio escondido hoje.",
                "Tempo nublado e o céu tá com aquele cinza característico.",
                "Muitas nuvens no céu, deixando o dia com um ar mais fechado.",
                "O sol faz jogo de esconder entre as nuvens.",
            ])
        elif "chuva" in desc or "rain" in desc:
            if "leve" in desc: return random.choice(["Chuvinha leve caindo.", "Uma garoa por aí, leve um guarda-chuva!", "Chuva fina por aqui."])
            if "forte" in desc: return random.choice(["Chuva forte! Cuidado nas ruas!", "Tá chovendo bastante!", "Temporal por aí, fique em segurança!"])
            return random.choice(["Tá chovendo, não esquece o guarda-chuva!", "Chuva por aqui.", "Tempo chuvoso por aqui."])
        elif "tempestade" in desc or "storm" in desc:
            return random.choice(["Atenção! Tempestade na região!", "Tempo instável com trovoadas!", "Cuidado com a tempestade!"])

        fallback = ["Temperatura agradável!", "Tempo bom por aí!"]
        if temp > 30:
            fallback = ["Noite quente por aqui, se hidrate!" if is_night else "Dia quente! Beba bastante água!"]
        elif temp < 15:
            fallback = ["Noite fria por aqui, se agasalhe!" if is_night else "Temperatura baixa, bom dia pra um café!"]
        return random.choice(fallback)
