import re


class NormalizationService:
    """Lógica literária para transformar texto de notícias em fala natural."""

    # Siglas e Abreviações (Dicionário da v2.8)
    TTS_ABREVIATIONS = {
        r"\bSTF\b": "Supremo Tribunal Federal",
        r"\bSTJ\b": "Superior Tribunal de Justiça",
        r"\bTSE\b": "Tribunal Superior Eleitoral",
        r"\bMEC\b": "Ministério da Educação",
        r"\bSUS\b": "Sistema Único de Saúde",
        r"\bPF\b": "Polícia Federal",
        r"\bPRF\b": "Polícia Rodoviária Federal",
        r"\bPIB\b": "Produto Interno Bruto",
        r"\bIPCA\b": "Índice de Preços ao Consumidor Amplo",
        r"\bSELIC\b": "Taxa Selic",
        r"\bBC\b": "Banco Central",
        r"\bkm/h\b": "quilômetros por hora",
        r"\bkm\b": "quilômetros",
        r"\bºC\b": "graus celsius",
        r"\%": " por cento",
        r"\&": " e ",
    }

    BRAZILIAN_STATES = {
        r"\bAC\b": "Acre", r"\bAL\b": "Alagoas", r"\bAP\b": "Amapá", r"\bAM\b": "Amazonas",
        r"\bBA\b": "Bahia", r"\bCE\b": "Ceará", r"\bDF\b": "Distrito Federal", r"\bES\b": "Espírito Santo",
        r"\bGO\b": "Goiás", r"\bMA\b": "Maranhão", r"\bMT\b": "Mato Grosso", r"\bMS\b": "Mato Grosso do Sul",
        r"\bMG\b": "Minas Gerais", r"\bPA\b": "Pará", r"\bPB\b": "Paraíba", r"\bPR\b": "Paraná",
        r"\bPE\b": "Pernambuco", r"\bPI\b": "Piauí", r"\bRJ\b": "Rio de Janeiro", r"\bRN\b": "Rio Grande do Norte",
        r"\bRS\b": "Rio Grande do Sul", r"\bRO\b": "Rondônia", r"\bRR\b": "Roraima", r"\bSC\b": "Santa Catarina",
        r"\bSP\b": "São Paulo", r"\bSE\b": "Sergipe", r"\bTO\b": "Tocantins"
    }

    def normalize(self, text: str) -> str:
        if not text: return ""
        res = text

        # 1. Moedas
        res = self._normalize_money(res)

        # 2. Datas e Horas
        res = self._normalize_date_time(res)

        # 3. Siglas e Estados
        for p, r in self.TTS_ABREVIATIONS.items():
            res = re.sub(p, r, res, flags=re.IGNORECASE)
        for p, r in self.BRAZILIAN_STATES.items():
            res = re.sub(p, r, res)

        # 4. Limpeza de Emojis
        res = re.sub(r'[^\u0000-\u007F\u00A0-\u00FF\u0100-\u017F\u0180-\u024F\u2010-\u2015\u2018-\u201D\u2022\u2026\u20AC]', '', res)

        return res.replace("  ", " ").strip()

    def _normalize_money(self, text: str) -> str:
        # Simplificado para o módulo
        return re.sub(r'R\$\s?(\d+(?:[\.,]\d+)?)', r'\1 reais', text)

    def _normalize_date_time(self, text: str) -> str:
        # Simplificado
        res = re.sub(r'(\d{1,2})/(\d{1,2})', r'\1 de \2', text)
        res = re.sub(r'(\d{1,2})[:h](\d{2})', r'\1 horas e \2 minutos', res)
        return res
