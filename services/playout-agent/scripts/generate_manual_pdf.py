"""Script para converter Manual MD para PDF"""


from reportlab.lib import colors
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def create_manual_pdf():
    """Cria o manual em PDF"""

    doc = SimpleDocTemplate(
        "docs/MANUAL_DO_USUARIO.pdf",
        pagesize=A4,
        rightMargin=2*cm,
        leftMargin=2*cm,
        topMargin=2*cm,
        bottomMargin=2*cm
    )

    # Estilos
    styles = getSampleStyleSheet()

    # Estilos customizados
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        spaceAfter=20,
        textColor=HexColor('#1a73e8'),
        alignment=1  # Center
    )

    h1_style = ParagraphStyle(
        'CustomH1',
        parent=styles['Heading1'],
        fontSize=18,
        spaceBefore=20,
        spaceAfter=10,
        textColor=HexColor('#1a73e8'),
        borderWidth=1,
        borderColor=HexColor('#1a73e8'),
        borderPadding=5
    )

    h2_style = ParagraphStyle(
        'CustomH2',
        parent=styles['Heading2'],
        fontSize=14,
        spaceBefore=15,
        spaceAfter=8,
        textColor=HexColor('#333333')
    )

    h3_style = ParagraphStyle(
        'CustomH3',
        parent=styles['Heading3'],
        fontSize=12,
        spaceBefore=10,
        spaceAfter=5,
        textColor=HexColor('#555555')
    )

    body_style = ParagraphStyle(
        'CustomBody',
        parent=styles['Normal'],
        fontSize=10,
        spaceBefore=5,
        spaceAfter=5,
        leading=14
    )

    code_style = ParagraphStyle(
        'Code',
        parent=styles['Normal'],
        fontSize=9,
        fontName='Courier',
        backColor=HexColor('#f5f5f5'),
        leftIndent=10,
        rightIndent=10,
        spaceBefore=5,
        spaceAfter=5
    )

    bullet_style = ParagraphStyle(
        'Bullet',
        parent=body_style,
        leftIndent=20,
        bulletIndent=10
    )

    # Conteúdo
    story = []

    # ==================== CAPA ====================
    story.append(Spacer(1, 3*cm))
    story.append(Paragraph("📻", ParagraphStyle('Emoji', fontSize=60, alignment=1)))
    story.append(Spacer(1, 1*cm))
    story.append(Paragraph("MANUAL DO USUÁRIO", title_style))
    story.append(Paragraph("MediaPlayout v2.0", ParagraphStyle('Subtitle', fontSize=16, alignment=1, textColor=HexColor('#666666'))))
    story.append(Spacer(1, 1*cm))
    story.append(Paragraph("Sistema Profissional de Automação de Rádio<br/>com Inteligência Artificial",
                          ParagraphStyle('Subtitle2', fontSize=12, alignment=1, textColor=HexColor('#888888'))))
    story.append(Spacer(1, 3*cm))
    story.append(Paragraph("Versão 2.0 | Fevereiro 2026",
                          ParagraphStyle('Date', fontSize=10, alignment=1, textColor=HexColor('#aaaaaa'))))
    story.append(PageBreak())

    # ==================== ÍNDICE ====================
    story.append(Paragraph("ÍNDICE", h1_style))
    story.append(Spacer(1, 0.5*cm))

    indice = [
        ("1. Introdução", "3"),
        ("2. Primeiros Passos", "4"),
        ("3. Interface Principal", "5"),
        ("4. Player de Áudio", "7"),
        ("5. Playlist e Biblioteca", "9"),
        ("6. Locução Automática (IA)", "11"),
        ("7. Notícias Automatizadas", "13"),
        ("8. Previsão do Tempo", "15"),
        ("9. Processamento de Áudio", "16"),
        ("10. Agendamento de Eventos", "19"),
        ("11. Configurações", "21"),
        ("12. FAQ - Perguntas Frequentes", "23"),
    ]

    for item, page in indice:
        story.append(Paragraph(f"{item} {'.'*50} {page}", body_style))

    story.append(PageBreak())

    # ==================== INTRODUÇÃO ====================
    story.append(Paragraph("1. INTRODUÇÃO", h1_style))

    story.append(Paragraph("O que é o MediaPlayout?", h2_style))
    story.append(Paragraph(
        "O <b>MediaPlayout</b> é um sistema completo de automação de rádio que combina tecnologia de ponta "
        "com facilidade de uso. É a solução perfeita para rádios que precisam de automação inteligente.",
        body_style
    ))
    story.append(Spacer(1, 0.3*cm))

    story.append(Paragraph("<b>Principais recursos:</b>", body_style))
    recursos = [
        "🎵 Player de áudio profissional com suporte a múltiplos formatos",
        "🤖 Inteligência Artificial para locução automática",
        "📰 Busca automatizada de notícias de portais brasileiros",
        "🌤️ Previsão do tempo em tempo real",
        "📅 Agendamento de eventos com Hard/Soft Start",
        "🎛️ Processamento de áudio profissional (EQ, Compressor, Spatial)"
    ]
    for r in recursos:
        story.append(Paragraph(f"• {r}", bullet_style))

    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("Para quem é este software?", h2_style))
    para_quem = [
        "Rádios comunitárias e web rádios",
        "DJs e produtores de áudio",
        "Estúdios de gravação",
        "Qualquer pessoa que precise automatizar reprodução de áudio"
    ]
    for p in para_quem:
        story.append(Paragraph(f"• {p}", bullet_style))

    story.append(PageBreak())

    # ==================== PRIMEIROS PASSOS ====================
    story.append(Paragraph("2. PRIMEIROS PASSOS", h1_style))

    story.append(Paragraph("Requisitos do Sistema", h2_style))

    req_data = [
        ['Componente', 'Mínimo', 'Recomendado'],
        ['Sistema Operacional', 'Windows 10', 'Windows 11'],
        ['RAM', '4 GB', '8 GB'],
        ['Processador', 'Dual Core', 'Quad Core'],
        ['Espaço em Disco', '500 MB', '2 GB'],
        ['Python', '3.10+', '3.13+']
    ]

    req_table = Table(req_data, colWidths=[5*cm, 4*cm, 4*cm])
    req_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1a73e8')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), HexColor('#f8f9fa')),
        ('GRID', (0, 0), (-1, -1), 1, HexColor('#dee2e6'))
    ]))
    story.append(req_table)
    story.append(Spacer(1, 0.5*cm))

    story.append(Paragraph("Dependências Necessárias", h2_style))
    deps = [
        "<b>VLC Media Player</b> - Motor de reprodução de áudio",
        "<b>PyQt6</b> - Interface gráfica moderna",
        "<b>Piper TTS</b> - Síntese de voz offline"
    ]
    for d in deps:
        story.append(Paragraph(f"• {d}", bullet_style))

    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("Iniciando o MediaPlayout", h2_style))
    steps = [
        "1. Navegue até a pasta do programa",
        "2. Execute: <font face='Courier'>python main_qml.py</font>",
        "3. Aguarde a tela de splash carregar",
        "4. A interface principal será exibida"
    ]
    for s in steps:
        story.append(Paragraph(s, body_style))

    story.append(PageBreak())

    # ==================== INTERFACE ====================
    story.append(Paragraph("3. INTERFACE PRINCIPAL", h1_style))

    story.append(Paragraph("Visão Geral", h2_style))
    story.append(Paragraph(
        "A interface do MediaPlayout é dividida em áreas funcionais para facilitar o uso:",
        body_style
    ))
    story.append(Spacer(1, 0.3*cm))

    interface_data = [
        ['Área', 'Função'],
        ['Menu Bar', 'Arquivo, Visualizar, Ajuda - acesso às funções principais'],
        ['Header', 'Player principal com controles de reprodução e volume'],
        ['Playlist', 'Lista de músicas para reprodução sequencial'],
        ['Notícias', 'Painel de boletins de notícias automatizados'],
        ['SidePanel', 'Explorer, Cartridge, Eventos e Biblioteca'],
        ['Status Bar', 'Informações de status do sistema']
    ]

    interface_table = Table(interface_data, colWidths=[3*cm, 10*cm])
    interface_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1a73e8')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('BACKGROUND', (0, 1), (-1, -1), HexColor('#f8f9fa')),
        ('GRID', (0, 0), (-1, -1), 1, HexColor('#dee2e6')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE')
    ]))
    story.append(interface_table)

    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("Header (Cabeçalho)", h2_style))
    story.append(Paragraph("O Header exibe informações da faixa atual e controles principais:", body_style))

    header_data = [
        ['Elemento', 'Função'],
        ['▶️ Play', 'Inicia reprodução'],
        ['⏸️ Pause', 'Pausa reprodução'],
        ['⏹️ Stop', 'Para completamente'],
        ['⏮️ Anterior', 'Faixa anterior'],
        ['⏭️ Próxima', 'Próxima faixa'],
        ['🔊 Volume', 'Ajusta volume master'],
        ['📊 VU Meter', 'Mostra níveis de áudio em tempo real']
    ]

    header_table = Table(header_data, colWidths=[3*cm, 10*cm])
    header_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HexColor('#28a745')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BACKGROUND', (0, 1), (-1, -1), HexColor('#f8f9fa')),
        ('GRID', (0, 0), (-1, -1), 1, HexColor('#dee2e6'))
    ]))
    story.append(header_table)

    story.append(PageBreak())

    # ==================== PLAYER ====================
    story.append(Paragraph("4. PLAYER DE ÁUDIO", h1_style))

    story.append(Paragraph("Formatos Suportados", h2_style))
    story.append(Paragraph("<b>Áudio:</b> MP3, WAV, FLAC, OGG, AAC, M4A, WMA", body_style))
    story.append(Paragraph("<b>Vídeo:</b> MP4, AVI, MKV, MOV (reproduz áudio ou vídeo completo)", body_style))

    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("Modos de Transição", h2_style))
    story.append(Paragraph("O sistema suporta transições suaves entre faixas:", body_style))

    fade_data = [
        ['Configuração', 'Descrição'],
        ['Fade In', 'Volume aumenta gradualmente no início da faixa'],
        ['Fade Out', 'Volume diminui gradualmente no final da faixa'],
        ['Duração', 'Configurável de 0 a 5000ms (5 segundos)']
    ]
    fade_table = Table(fade_data, colWidths=[3*cm, 10*cm])
    fade_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HexColor('#6f42c1')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BACKGROUND', (0, 1), (-1, -1), HexColor('#f8f9fa')),
        ('GRID', (0, 0), (-1, -1), 1, HexColor('#dee2e6'))
    ]))
    story.append(fade_table)

    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("Overlay (Carimbo)", h2_style))
    story.append(Paragraph(
        "O sistema de Overlay permite tocar áudio <b>sobre</b> a música principal. "
        "Ideal para vinhetas, hora certa e anúncios rápidos.",
        body_style
    ))

    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph("Trilha de Fundo (Bed)", h2_style))
    story.append(Paragraph(
        "Música de fundo em volume baixo durante locuções e notícias. "
        "Pode ser ativada automaticamente pelo sistema.",
        body_style
    ))

    story.append(PageBreak())

    # ==================== PLAYLIST ====================
    story.append(Paragraph("5. PLAYLIST E BIBLIOTECA", h1_style))

    story.append(Paragraph("Adicionar Músicas", h2_style))

    story.append(Paragraph("<b>Método 1 - Arrastar e Soltar:</b>", body_style))
    story.append(Paragraph("Selecione arquivos no Windows Explorer e arraste para a área da Playlist.", bullet_style))

    story.append(Paragraph("<b>Método 2 - Menu Arquivo:</b>", body_style))
    story.append(Paragraph("Clique em Arquivo → Abrir Pasta e selecione uma pasta com músicas.", bullet_style))

    story.append(Paragraph("<b>Método 3 - Explorer Lateral:</b>", body_style))
    story.append(Paragraph("Navegue pelo SidePanel → Explorer e clique duplo em arquivos.", bullet_style))

    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("Organizar Playlist", h2_style))

    org_data = [
        ['Ação', 'Como Fazer'],
        ['Mover item', 'Arraste para nova posição'],
        ['Remover item', 'Clique direito → Remover'],
        ['Limpar tudo', 'Menu → Limpar Playlist']
    ]
    org_table = Table(org_data, colWidths=[4*cm, 9*cm])
    org_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HexColor('#fd7e14')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BACKGROUND', (0, 1), (-1, -1), HexColor('#f8f9fa')),
        ('GRID', (0, 0), (-1, -1), 1, HexColor('#dee2e6'))
    ]))
    story.append(org_table)

    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("Salvar e Carregar Playlist", h2_style))
    story.append(Paragraph("<b>Salvar:</b> Arquivo → Salvar Playlist → Escolha nome (formato .json)", body_style))
    story.append(Paragraph("<b>Carregar:</b> Arquivo → Carregar Playlist → Selecione arquivo .json", body_style))

    story.append(PageBreak())

    # ==================== IA ====================
    story.append(Paragraph("6. LOCUÇÃO AUTOMÁTICA (IA)", h1_style))

    story.append(Paragraph("Visão Geral", h2_style))
    story.append(Paragraph(
        "O MediaPlayout possui um sistema de locução automática usando <b>Piper TTS</b> para síntese de voz "
        "offline de alta qualidade, com templates dinâmicos para variações naturais nas frases.",
        body_style
    ))

    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("Anunciador de Músicas", h2_style))
    story.append(Paragraph(
        "Gera locuções automáticas antes das músicas. Exemplo:",
        body_style
    ))
    story.append(Paragraph(
        "<i>\"E agora, Roberto Carlos cantando Detalhes!\"</i>",
        ParagraphStyle('Quote', parent=body_style, leftIndent=30, textColor=HexColor('#666666'), fontName='Helvetica-Oblique')
    ))

    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph("Estilos Disponíveis", h2_style))

    estilos_data = [
        ['Estilo', 'Exemplo de Locução'],
        ['Natural', '"Vem aí Roberto Carlos com Detalhes"'],
        ['Formal', '"A seguir, Roberto Carlos interpretando Detalhes"'],
        ['Energetic', '"Aumenta o som! Roberto Carlos chegando!"'],
        ['Romantic', '"Pra quem está apaixonado, Roberto Carlos..."'],
        ['Flashback', '"Direto do túnel do tempo, Roberto Carlos!"']
    ]
    estilos_table = Table(estilos_data, colWidths=[3*cm, 10*cm])
    estilos_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HexColor('#e83e8c')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BACKGROUND', (0, 1), (-1, -1), HexColor('#f8f9fa')),
        ('GRID', (0, 0), (-1, -1), 1, HexColor('#dee2e6'))
    ]))
    story.append(estilos_table)

    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("Configuração", h2_style))
    story.append(Paragraph("Acesse Configurações → Rádio IA para configurar:", body_style))
    config_ia = [
        "<b>Frequência:</b> A cada X músicas (1-10)",
        "<b>Estilo:</b> natural, formal, energetic, romantic, flashback",
        "<b>Voz:</b> Escolha o locutor virtual"
    ]
    for c in config_ia:
        story.append(Paragraph(f"• {c}", bullet_style))

    story.append(PageBreak())

    # ==================== NOTÍCIAS ====================
    story.append(Paragraph("7. NOTÍCIAS AUTOMATIZADAS", h1_style))

    story.append(Paragraph("Fontes de Notícias", h2_style))
    story.append(Paragraph("O MediaPlayout busca notícias automaticamente de diversos portais:", body_style))

    fontes_data = [
        ['Fonte', 'Categorias Disponíveis'],
        ['G1', 'Geral, Política, Economia, Tecnologia, Esportes'],
        ['UOL', 'Últimas notícias'],
        ['Folha', 'Cotidiano, Poder, Mercado'],
        ['Brasil 61', 'Notícias em áudio (com arquivo MP3)'],
        ['Google News', 'Agregador de múltiplas fontes']
    ]
    fontes_table = Table(fontes_data, colWidths=[3*cm, 10*cm])
    fontes_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HexColor('#17a2b8')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BACKGROUND', (0, 1), (-1, -1), HexColor('#f8f9fa')),
        ('GRID', (0, 0), (-1, -1), 1, HexColor('#dee2e6'))
    ]))
    story.append(fontes_table)

    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("Boletim de Notícias", h2_style))
    story.append(Paragraph(
        "Um resumo das principais notícias formatado para leitura no ar:",
        body_style
    ))
    story.append(Paragraph(
        "<i>\"São 10 horas e estas são as principais notícias: "
        "Economia brasileira cresce 2% no trimestre... "
        "Confira mais informações ao longo do dia!\"</i>",
        ParagraphStyle('Quote', parent=body_style, leftIndent=30, textColor=HexColor('#666666'), fontName='Helvetica-Oblique')
    ))

    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph("Modos de Leitura", h2_style))
    modos_leitura = [
        "<b>Títulos apenas:</b> Lê só os títulos das notícias",
        "<b>Completo:</b> Lê título + resumo",
        "<b>Deep Scrape:</b> Busca conteúdo completo do site"
    ]
    for m in modos_leitura:
        story.append(Paragraph(f"• {m}", bullet_style))

    story.append(PageBreak())

    # ==================== TEMPO ====================
    story.append(Paragraph("8. PREVISÃO DO TEMPO", h1_style))

    story.append(Paragraph("Configuração", h2_style))
    story.append(Paragraph("Acesse Configurações → Notícias → Previsão do Tempo:", body_style))
    tempo_config = [
        "<b>Cidade:</b> Escolha a cidade para previsão",
        "<b>Intervalo:</b> Frequência de atualização automática"
    ]
    for t in tempo_config:
        story.append(Paragraph(f"• {t}", bullet_style))

    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("API de Clima", h2_style))
    story.append(Paragraph("O MediaPlayout usa o <b>Open-Meteo</b>:", body_style))
    api_vantagens = [
        "✅ Gratuito (10.000 requisições/dia)",
        "✅ Não requer API key",
        "✅ Dados precisos e atualizados"
    ]
    for a in api_vantagens:
        story.append(Paragraph(a, bullet_style))

    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("Exemplo de Locução", h2_style))
    story.append(Paragraph(
        "<i>\"Previsão do tempo para São Paulo! "
        "Agora são 25 graus, com céu parcialmente nublado. "
        "Máxima de 28 e mínima de 18 graus hoje. "
        "Umidade em 65%. Vento leve do Nordeste.\"</i>",
        ParagraphStyle('Quote', parent=body_style, leftIndent=30, textColor=HexColor('#666666'), fontName='Helvetica-Oblique')
    ))

    story.append(PageBreak())

    # ==================== AUDIO ====================
    story.append(Paragraph("9. PROCESSAMENTO DE ÁUDIO", h1_style))

    story.append(Paragraph("Equalizador", h2_style))
    story.append(Paragraph(
        "O equalizador ajusta frequências do áudio para melhorar a qualidade. "
        "Possui 10 bandas de frequência (60Hz a 16kHz).",
        body_style
    ))

    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph("Presets de EQ Disponíveis", h3_style))

    eq_data = [
        ['Preset', 'Uso Recomendado'],
        ['Flat', 'Neutro, sem alteração'],
        ['Rock', 'Músicas de rock e pop'],
        ['Pop', 'Músicas pop atuais'],
        ['Jazz', 'Jazz e blues'],
        ['Classical', 'Música clássica'],
        ['Vocal', 'Podcasts e locuções'],
        ['Radio', 'Otimizado para transmissão'],
        ['Bass Boost', 'Realçar graves'],
        ['Treble Boost', 'Realçar agudos']
    ]
    eq_table = Table(eq_data, colWidths=[4*cm, 9*cm])
    eq_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HexColor('#20c997')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BACKGROUND', (0, 1), (-1, -1), HexColor('#f8f9fa')),
        ('GRID', (0, 0), (-1, -1), 1, HexColor('#dee2e6'))
    ]))
    story.append(eq_table)

    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("Compressor", h2_style))
    story.append(Paragraph(
        "Controla a dinâmica do áudio, reduzindo a diferença entre partes altas e baixas. "
        "Essencial para transmissões de rádio profissionais.",
        body_style
    ))

    comp_data = [
        ['Parâmetro', 'Descrição', 'Faixa'],
        ['Threshold', 'Nível onde a compressão começa', '-50 a 0 dB'],
        ['Ratio', 'Intensidade da compressão', '1:1 a 20:1'],
        ['Attack', 'Velocidade de resposta', '1-500 ms'],
        ['Release', 'Tempo de recuperação', '10-2000 ms'],
        ['Makeup Gain', 'Ganho de compensação', '-20 a +20 dB']
    ]
    comp_table = Table(comp_data, colWidths=[3*cm, 6*cm, 4*cm])
    comp_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HexColor('#6610f2')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BACKGROUND', (0, 1), (-1, -1), HexColor('#f8f9fa')),
        ('GRID', (0, 0), (-1, -1), 1, HexColor('#dee2e6'))
    ]))
    story.append(comp_table)

    story.append(PageBreak())

    # ==================== AGENDAMENTO ====================
    story.append(Paragraph("10. AGENDAMENTO DE EVENTOS", h1_style))

    story.append(Paragraph("O que é?", h2_style))
    story.append(Paragraph(
        "O sistema de agendamento permite programar ações automáticas como trocar de playlist, "
        "tocar vinhetas em horários específicos ou iniciar boletins de notícias.",
        body_style
    ))

    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("Tipos de Evento", h2_style))

    eventos_data = [
        ['Tipo', 'Comportamento', 'Uso Típico'],
        ['Hard Start', 'Interrompe imediatamente', 'Hora certa, boletins obrigatórios'],
        ['Soft Start', 'Espera música acabar', 'Transições suaves, vinhetas']
    ]
    eventos_table = Table(eventos_data, colWidths=[3*cm, 5*cm, 5*cm])
    eventos_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HexColor('#dc3545')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BACKGROUND', (0, 1), (-1, -1), HexColor('#f8f9fa')),
        ('GRID', (0, 0), (-1, -1), 1, HexColor('#dee2e6'))
    ]))
    story.append(eventos_table)

    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("Criando um Evento", h2_style))
    story.append(Paragraph("1. Acesse SidePanel → 📅 Eventos", body_style))
    story.append(Paragraph("2. Clique em ➕ Novo Evento", body_style))
    story.append(Paragraph("3. Preencha os campos:", body_style))

    campos_data = [
        ['Campo', 'Descrição'],
        ['Nome', 'Identificação do evento'],
        ['Horários', 'Lista de horários (HH:MM:SS)'],
        ['Dias da Semana', 'Quais dias deve executar'],
        ['Tipo', 'Hard Start ou Soft Start'],
        ['Ação', 'Arquivo ou comando a executar']
    ]
    campos_table = Table(campos_data, colWidths=[4*cm, 9*cm])
    campos_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HexColor('#ffc107')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BACKGROUND', (0, 1), (-1, -1), HexColor('#f8f9fa')),
        ('GRID', (0, 0), (-1, -1), 1, HexColor('#dee2e6'))
    ]))
    story.append(campos_table)

    story.append(PageBreak())

    # ==================== CONFIGURAÇÕES ====================
    story.append(Paragraph("11. CONFIGURAÇÕES", h1_style))

    story.append(Paragraph("Acessando", h2_style))
    story.append(Paragraph("Menu → Configurações ou atalho no Header", body_style))

    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("Abas Disponíveis", h2_style))

    config_data = [
        ['Aba', 'Opções Principais'],
        ['📁 Explorador', 'Pasta Master, Logo da Rádio'],
        ['📰 Notícias', 'Fontes, Máximo por boletim, Cidade (tempo)'],
        ['🎛️ Áudio', 'Modo (Auto/Manual), Preset EQ, Fade In/Out'],
        ['⏰ Scheduler', 'Ativar/desativar, Gerenciar eventos'],
        ['🤖 Rádio IA', 'Anunciador, Frequência, Estilo, Vozes'],
        ['🖥️ Geral', 'Modo Startup, Delay inicial'],
        ['🔌 Saídas', 'Dispositivo Principal, Pré-escuta']
    ]
    config_table = Table(config_data, colWidths=[3*cm, 10*cm])
    config_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HexColor('#343a40')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BACKGROUND', (0, 1), (-1, -1), HexColor('#f8f9fa')),
        ('GRID', (0, 0), (-1, -1), 1, HexColor('#dee2e6'))
    ]))
    story.append(config_table)

    story.append(PageBreak())

    # ==================== FAQ ====================
    story.append(Paragraph("12. FAQ - PERGUNTAS FREQUENTES", h1_style))

    # Categoria: Instalação
    story.append(Paragraph("Instalação e Configuração", h2_style))

    story.append(Paragraph("<b>❓ O programa não abre, o que fazer?</b>", body_style))
    story.append(Paragraph("Verifique:", body_style))
    story.append(Paragraph("• Python 3.10+ está instalado", bullet_style))
    story.append(Paragraph("• VLC Media Player está instalado", bullet_style))
    story.append(Paragraph("• Execute no terminal para ver erros: python main_qml.py", bullet_style))

    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph("<b>❓ Como instalo as dependências?</b>", body_style))
    story.append(Paragraph("<font face='Courier'>pip install PyQt6 aiohttp feedparser</font>", code_style))

    story.append(Spacer(1, 0.5*cm))

    # Categoria: Uso
    story.append(Paragraph("Uso Diário", h2_style))

    story.append(Paragraph("<b>❓ Como faço para a rádio tocar 24 horas?</b>", body_style))
    story.append(Paragraph("• Configure uma playlist grande", bullet_style))
    story.append(Paragraph("• Ative modo Repeat All", bullet_style))
    story.append(Paragraph("• Configure eventos para variar a programação", bullet_style))

    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph("<b>❓ As locuções estão repetitivas, o que fazer?</b>", body_style))
    story.append(Paragraph("• Adicione mais templates em data/templates/announcer/styles.json", bullet_style))
    story.append(Paragraph("• Alterne entre estilos diferentes ao longo do dia", bullet_style))

    story.append(Spacer(1, 0.5*cm))

    # Categoria: Áudio
    story.append(Paragraph("Áudio e Qualidade", h2_style))

    story.append(Paragraph("<b>❓ O áudio está distorcendo, como resolver?</b>", body_style))
    story.append(Paragraph("• Reduza o Preamp do equalizador", bullet_style))
    story.append(Paragraph("• Diminua o Makeup Gain do compressor", bullet_style))
    story.append(Paragraph("• Use preset 'Flat' para resetar", bullet_style))

    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph("<b>❓ Qual preset de EQ usar para rádio?</b>", body_style))
    story.append(Paragraph(
        "Recomendamos o preset <b>Radio</b>: otimizado para transmissão FM/Web, "
        "realça presença vocal e mantém clareza.",
        body_style
    ))

    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph("<b>❓ O volume entre músicas é muito diferente</b>", body_style))
    story.append(Paragraph(
        "Ative o compressor com preset <b>Broadcast</b>: normaliza volumes automaticamente "
        "seguindo padrão profissional de rádio.",
        body_style
    ))

    story.append(Spacer(1, 0.5*cm))

    # Categoria: Problemas
    story.append(Paragraph("Solução de Problemas", h2_style))

    story.append(Paragraph("<b>❓ As notícias não estão carregando</b>", body_style))
    story.append(Paragraph("• Verifique conexão com internet", bullet_style))
    story.append(Paragraph("• Confirme que as fontes estão ativas nas configurações", bullet_style))
    story.append(Paragraph("• Clique em 🔄 Atualizar no painel de notícias", bullet_style))

    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph("<b>❓ Meu evento agendado não executou</b>", body_style))
    story.append(Paragraph("• Verifique se o Scheduler está ativado", bullet_style))
    story.append(Paragraph("• Confirme que o evento está habilitado (toggle verde)", bullet_style))
    story.append(Paragraph("• Verifique se o dia da semana está marcado", bullet_style))
    story.append(Paragraph("• Confirme que o arquivo/caminho existe", bullet_style))

    story.append(Spacer(1, 0.5*cm))

    # Categoria: Dicas
    story.append(Paragraph("Dicas e Truques", h2_style))

    dicas_data = [
        ['Atalho', 'Ação'],
        ['Espaço', 'Play/Pause'],
        ['Ctrl+O', 'Abrir pasta'],
        ['Ctrl+S', 'Salvar playlist'],
        ['Esc', 'Fechar popup']
    ]
    dicas_table = Table(dicas_data, colWidths=[4*cm, 9*cm])
    dicas_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HexColor('#28a745')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('BACKGROUND', (0, 1), (-1, -1), HexColor('#f8f9fa')),
        ('GRID', (0, 0), (-1, -1), 1, HexColor('#dee2e6'))
    ]))
    story.append(dicas_table)

    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("<b>💡 Dica de Performance:</b>", body_style))
    story.append(Paragraph("• Mantenha playlists com menos de 1000 itens", bullet_style))
    story.append(Paragraph("• Use arquivos MP3 ao invés de FLAC para economia de memória", bullet_style))
    story.append(Paragraph("• Feche o painel de news quando não estiver usando", bullet_style))

    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("<b>💡 Backup Recomendado:</b>", body_style))
    story.append(Paragraph("• data/settings.json - Suas configurações", bullet_style))
    story.append(Paragraph("• data/events.json - Eventos agendados", bullet_style))
    story.append(Paragraph("• Suas playlists salvas (.json)", bullet_style))

    # Rodapé final
    story.append(Spacer(1, 1*cm))
    story.append(Paragraph(
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        ParagraphStyle('Line', alignment=1, textColor=HexColor('#cccccc'))
    ))
    story.append(Paragraph(
        "MediaPlayout v2.0 | Manual criado em Fevereiro 2026",
        ParagraphStyle('Footer', fontSize=9, alignment=1, textColor=HexColor('#888888'))
    ))

    # Build PDF
    doc.build(story)
    print("✅ PDF gerado com sucesso: docs/MANUAL_DO_USUARIO.pdf")


if __name__ == "__main__":
    create_manual_pdf()
