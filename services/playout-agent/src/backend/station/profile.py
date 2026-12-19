"""
═══════════════════════════════════════════════════════════════════════════════
                    Station Profile - Modelo de Dados
═══════════════════════════════════════════════════════════════════════════════

Modelo completo para cadastro de rádio/TV web.
"""

from dataclasses import asdict, dataclass, field
from typing import List


@dataclass
class CompanyInfo:
    """Dados da Empresa/Entidade"""
    razao_social: str = ""
    nome_fantasia: str = ""
    cnpj: str = ""
    inscricao_estadual: str = ""
    data_fundacao: str = ""  # ISO format: YYYY-MM-DD
    tipo_veiculo: str = "web_radio"  # web_radio, fm, am, tv_web, podcast
    categoria: str = "comercial"  # comercial, comunitaria, educativa


@dataclass
class AddressInfo:
    """Endereço e Localização"""
    cep: str = ""
    logradouro: str = ""
    numero: str = ""
    complemento: str = ""
    bairro: str = ""
    cidade: str = ""
    estado: str = ""
    pais: str = "Brasil"
    latitude: float = 0.0
    longitude: float = 0.0


@dataclass
class ContactInfo:
    """Contatos"""
    telefone_principal: str = ""
    whatsapp: str = ""
    email_comercial: str = ""
    email_ouvintes: str = ""
    site_oficial: str = ""
    app_ios: str = ""
    app_android: str = ""


@dataclass
class SocialMedia:
    """Redes Sociais"""
    instagram: str = ""
    facebook: str = ""
    twitter: str = ""
    youtube: str = ""
    tiktok: str = ""
    linkedin: str = ""
    twitch: str = ""


@dataclass
class StreamingInfo:
    """Dados Técnicos de Streaming (Encoder)"""
    servidor_endereco: str = ""
    porta: int = 8000
    mount_point: str = "/live"
    usuario: str = "source"
    senha_stream: str = ""      # Senha do encoder/mount
    senha_admin: str = ""       # Senha administrativa do servidor
    formato: str = "mp3"        # mp3, aac, ogg, flac
    bitrate: int = 128          # kbps
    servidor_tipo: str = "icecast" # icecast, shoutcast, azuracast, outro
    dispositivo_audio: str = "" # Nome do dispositivo dshow (Entrada)
    dispositivo_reproducao: str = "" # Nome do dispositivo VLC (Saída)
    dispositivo_microfone: str = "" # Nome do dispositivo de microfone (Entrada)
    url_backup: str = ""


@dataclass
class AnatelInfo:
    """Dados ANATEL/Regulatórios"""
    numero_outorga: str = ""
    frequencia: str = ""  # Ex: 98.7 FM
    potencia_watts: int = 0
    prefixo: str = ""
    classe_operacao: str = ""  # A, B, C
    area_cobertura: str = ""
    validade_licenca: str = ""  # ISO format


@dataclass
class VisualIdentity:
    """Identidade Visual"""
    logo_principal: str = ""  # Path to file
    logo_quadrado: str = ""
    logo_mono: str = ""
    cor_primaria: str = "#1a73e8"
    cor_secundaria: str = "#ffffff"
    banner: str = ""
    slogan: str = ""


@dataclass
class ProgrammingInfo:
    """Programação e Conteúdo"""
    genero_principal: str = "pop"
    generos_secundarios: List[str] = field(default_factory=list)
    formato: str = "musical"  # musical, talk, misto, jornalistico
    publico_alvo: str = ""
    idioma_principal: str = "pt-BR"
    fuso_horario: str = "America/Sao_Paulo"
    horario_operacao: str = "24h"


@dataclass
class TeamMember:
    """Membro da Equipe"""
    nome: str = ""
    cargo: str = ""
    telefone: str = ""
    email: str = ""


@dataclass
class TeamInfo:
    """Equipe"""
    diretor: TeamMember = field(default_factory=TeamMember)
    diretor_programacao: TeamMember = field(default_factory=TeamMember)
    locutores: List[str] = field(default_factory=list)
    contato_comercial: TeamMember = field(default_factory=TeamMember)
    contato_tecnico: TeamMember = field(default_factory=TeamMember)


@dataclass
class MetricsInfo:
    """Métricas (preenchido automaticamente)"""
    ouvintes_media: int = 0
    ouvintes_pico: int = 0
    streams_mes: int = 0
    ranking_diretorios: int = 0
    ultima_atualizacao: str = ""


@dataclass
class StationProfile:
    """Perfil Completo da Estação"""
    # Identificador único
    id: str = ""

    # Seções
    empresa: CompanyInfo = field(default_factory=CompanyInfo)
    endereco: AddressInfo = field(default_factory=AddressInfo)
    contatos: ContactInfo = field(default_factory=ContactInfo)
    redes_sociais: SocialMedia = field(default_factory=SocialMedia)
    streaming: StreamingInfo = field(default_factory=StreamingInfo)
    anatel: AnatelInfo = field(default_factory=AnatelInfo)
    identidade: VisualIdentity = field(default_factory=VisualIdentity)
    programacao: ProgrammingInfo = field(default_factory=ProgrammingInfo)
    equipe: TeamInfo = field(default_factory=TeamInfo)
    metricas: MetricsInfo = field(default_factory=MetricsInfo)

    # Metadados
    criado_em: str = ""
    atualizado_em: str = ""

    def to_dict(self) -> dict:
        """Converte para dicionário"""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> 'StationProfile':
        """Cria instância a partir de dicionário"""
        profile = cls()

        if 'id' in data:
            profile.id = data['id']

        if 'empresa' in data:
            profile.empresa = CompanyInfo(**data['empresa'])

        if 'endereco' in data:
            profile.endereco = AddressInfo(**data['endereco'])

        if 'contatos' in data:
            profile.contatos = ContactInfo(**data['contatos'])

        if 'redes_sociais' in data:
            profile.redes_sociais = SocialMedia(**data['redes_sociais'])

        if 'streaming' in data:
            s = data['streaming']
            profile.streaming = StreamingInfo(
                servidor_endereco=s.get('servidor_endereco', ''),
                porta=s.get('porta', 8000),
                mount_point=s.get('mount_point', '/live'),
                usuario=s.get('usuario', 'source'),
                senha_stream=s.get('senha_stream', ''),
                senha_admin=s.get('senha_admin', ''),
                formato=s.get('formato', 'mp3'),
                bitrate=s.get('bitrate', 128),
                servidor_tipo=s.get('servidor_tipo', 'icecast'),
                dispositivo_audio=s.get('dispositivo_audio', ''),
                dispositivo_reproducao=s.get('dispositivo_reproducao', ''),
                dispositivo_microfone=s.get('dispositivo_microfone', ''),
                url_backup=s.get('url_backup', '')
            )

        if 'anatel' in data:
            profile.anatel = AnatelInfo(**data['anatel'])

        if 'identidade' in data:
            profile.identidade = VisualIdentity(**data['identidade'])

        if 'programacao' in data:
            prog_data = data['programacao']
            profile.programacao = ProgrammingInfo(
                genero_principal=prog_data.get('genero_principal', 'pop'),
                generos_secundarios=prog_data.get('generos_secundarios', []),
                formato=prog_data.get('formato', 'musical'),
                publico_alvo=prog_data.get('publico_alvo', ''),
                idioma_principal=prog_data.get('idioma_principal', 'pt-BR'),
                fuso_horario=prog_data.get('fuso_horario', 'America/Sao_Paulo'),
                horario_operacao=prog_data.get('horario_operacao', '24h'),
            )

        if 'equipe' in data:
            eq = data['equipe']
            profile.equipe = TeamInfo(
                diretor=TeamMember(**eq.get('diretor', {})) if eq.get('diretor') else TeamMember(),
                diretor_programacao=TeamMember(**eq.get('diretor_programacao', {})) if eq.get('diretor_programacao') else TeamMember(),
                locutores=eq.get('locutores', []),
                contato_comercial=TeamMember(**eq.get('contato_comercial', {})) if eq.get('contato_comercial') else TeamMember(),
                contato_tecnico=TeamMember(**eq.get('contato_tecnico', {})) if eq.get('contato_tecnico') else TeamMember(),
            )

        if 'metricas' in data:
            profile.metricas = MetricsInfo(**data['metricas'])

        profile.criado_em = data.get('criado_em', '')
        profile.atualizado_em = data.get('atualizado_em', '')

        return profile


# Constantes para dropdowns
TIPOS_VEICULO = [
    ("web_radio", "Web Rádio"),
    ("fm", "Rádio FM"),
    ("am", "Rádio AM"),
    ("tv_web", "TV Web"),
    ("podcast", "Podcast"),
]

CATEGORIAS = [
    ("comercial", "Comercial"),
    ("comunitaria", "Comunitária"),
    ("educativa", "Educativa"),
]

ESTADOS_BR = [
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA",
    "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN",
    "RS", "RO", "RR", "SC", "SP", "SE", "TO"
]

FORMATOS_STREAM = [
    ("mp3", "MP3"),
    ("aac", "AAC"),
    ("ogg", "OGG Vorbis"),
    ("flac", "FLAC"),
]

BITRATES = [64, 96, 128, 192, 256, 320]

SERVIDORES_STREAM = [
    ("icecast", "Icecast"),
    ("shoutcast", "Shoutcast"),
    ("wowza", "Wowza"),
    ("azuracast", "AzuraCast"),
    ("outro", "Outro"),
]

GENEROS_MUSICAIS = [
    "Pop", "Rock", "Sertanejo", "Gospel", "Forró", "MPB", "Pagode",
    "Samba", "Axé", "Eletrônica", "Hip-Hop", "Funk", "Jazz",
    "Blues", "Clássica", "Country", "Reggae", "R&B", "Soul",
    "Metal", "Indie", "Folk", "Bossa Nova", "Romântica",
]

FORMATOS_PROGRAMACAO = [
    ("musical", "Musical"),
    ("talk", "Talk Show"),
    ("misto", "Misto"),
    ("jornalistico", "Jornalístico"),
    ("esportivo", "Esportivo"),
    ("religioso", "Religioso"),
]

IDIOMAS = [
    ("pt-BR", "Português (Brasil)"),
    ("pt-PT", "Português (Portugal)"),
    ("es", "Espanhol"),
    ("en", "Inglês"),
]

FUSOS_HORARIOS = [
    ("America/Sao_Paulo", "Brasília (GMT-3)"),
    ("America/Manaus", "Manaus (GMT-4)"),
    ("America/Rio_Branco", "Rio Branco (GMT-5)"),
    ("America/Noronha", "Fernando de Noronha (GMT-2)"),
]
