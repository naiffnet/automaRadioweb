import json
import os
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

# Caminhos
cache_path = r'data\cache\news_cache.json'
output_path = 'materias_jornalisticas.txt'

def export_news():
    if not os.path.exists(cache_path):
        print(f"Erro: Arquivo {cache_path} não encontrado.")
        return

    with open(cache_path, 'r', encoding='utf-8') as f:
        try:
            data = json.load(f)
        except Exception as e:
            print(f"Erro ao ler JSON: {e}")
            return

    news_list = []
    categories = data.get('categories', {})

    # Data atual para o filtro (referência: 2026-02-06 como no sistema)
    # Usamos timezone.utc para comparação segura com datas RFC
    now = datetime.now(timezone.utc)
    limit_date = now - timedelta(days=3)

    total_found = 0
    filtered_out_old = 0
    filtered_out_source = 0

    # Coleta todas as notícias de todas as categorias
    for cat_name, items in categories.items():
        for item in items:
            total_found += 1
            source = item.get('source', '')

            # Filtro de Fonte: Excluir 'Guia do Estudante'
            if source == 'Guia do Estudante':
                filtered_out_source += 1
                continue

            # Filtro de Data: Notícias mais antigas que 3 dias
            pub_date_str = item.get('published', '')
            is_recent = True

            try:
                if pub_date_str:
                    # Converte a string RFC para datetime objeto
                    pub_dt = parsedate_to_datetime(pub_date_str)

                    # Se não tiver timezone, assume UTC
                    if pub_dt.tzinfo is None:
                        pub_dt = pub_dt.replace(tzinfo=timezone.utc)

                    if pub_dt < limit_date:
                        is_recent = False
            except Exception:
                # Se falhar o parse, mantemos por segurança
                pass

            # Filtro de Mídia (Sincronizado com NewsCacheService)
            # Só exportamos se tiver imagem OU áudio, mantendo os filtros anteriores
            # mas permitindo bypass se tiver áudio.
            has_image = bool(item.get('image_url', '').strip())
            has_audio = bool(item.get('audio_url', '').strip())

            # Se não tem nada de mídia, pula por economia
            if not has_image and not has_audio:
                continue

            # Bypass de Filtros: Se tiver áudio original, inclue por prioridade
            if not is_recent and not has_audio:
                filtered_out_old += 1
                continue

            if source == "Guia do Estudante" and not has_audio:
                filtered_out_source += 1
                continue

            # Garante que temos a categoria
            if 'category_assigned' not in item:
                item['category_assigned'] = cat_name
            news_list.append(item)

    # Ordenar por data (decrescente)
    try:
        news_list.sort(key=lambda x: parsedate_to_datetime(x.get('published', ''))
                       if x.get('published') else datetime.min.replace(tzinfo=timezone.utc),
                       reverse=True)
    except:
        news_list.sort(key=lambda x: x.get('published', ''), reverse=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("RELATÓRIO DE NOTÍCIAS RECENTES (ÚLTIMOS 3 DIAS)\n")
        f.write(f"TOTAL EXPORTADO: {len(news_list)}\n")
        f.write("FILTROS APLICADOS:\n")
        f.write(f" - Ignoradas por data (>3 dias): {filtered_out_old}\n")
        f.write(f" - Ignoradas por fonte (Guia do Estudante): {filtered_out_source}\n")
        f.write("=" * 80 + "\n")
        f.write(f"Data de Referência: {now.strftime('%d/%m/%Y %H:%M:%S')} UTC\n")
        f.write(f"Limite para Corte: {limit_date.strftime('%d/%m/%Y %H:%M:%S')} UTC\n")
        f.write("=" * 80 + "\n\n")

        for i, news in enumerate(news_list, 1):
            f.write(f"--- MATÉRIA {i} de {len(news_list)} ---\n")
            f.write(f"ID: {news.get('id', 'N/A')}\n")
            f.write(f"CATEGORIA: {news.get('category_assigned', 'N/A').upper()}\n")
            f.write(f"FONTE: {news.get('source', 'N/A')}\n")
            f.write(f"DATA: {news.get('published', 'N/A')}\n")
            f.write(f"TÍTULO: {news.get('title', 'N/A')}\n")

            # Thumbnail (Nova funcionalidade)
            image_url = news.get('image_url', '').strip()
            if image_url:
                f.write(f"THUMBNAIL: {image_url}\n")

            subtitle = news.get('subtitle', '').strip()
            if subtitle:
                f.write(f"SUBTÍTULO/RESUMO: {subtitle}\n")

            content = news.get('description', '').strip()
            if not content:
                content = news.get('summary', '').strip()

            # Se ainda não tiver conteúdo, tenta o campo oposto se for maior
            if news.get('summary') and len(news.get('summary')) > len(content):
                content = news.get('summary').strip()

            f.write(f"CONTEÚDO INTEGRAL:\n{content if content else '[Sem conteúdo de texto disponível no cache]'}\n")
            f.write(f"URL ORIGINAL: {news.get('url', 'N/A')}\n")

            audio_url = news.get('audio_url', '').strip()
            if audio_url:
                f.write(f"URL DE ÁUDIO: {audio_url}\n")

            f.write("-" * 80 + "\n\n")

    print(f"Sucesso! {len(news_list)} notícias exportadas.")
    print(f"Filtro de Data: {filtered_out_old} antigas ignoradas.")
    print(f"Filtro de Fonte: {filtered_out_source} de 'Guia do Estudante' ignoradas.")
    print(f"Total processado no cache: {total_found}")

if __name__ == "__main__":
    export_news()

