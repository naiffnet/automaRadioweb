import os
import xml.etree.ElementTree as ET


def parse_google_news_rss(file_path):
    tree = ET.parse(file_path)
    root = tree.getroot()
    items = []
    for item in root.findall('.//item'):
        title = item.find('title').text if item.find('title') is not None else 'No Title'
        link = item.find('link').text if item.find('link') is not None else '#'
        pub_date = item.find('pubDate').text if item.find('pubDate') is not None else ''
        description = item.find('description').text if item.find('description') is not None else ''
        source = item.find('source').text if item.find('source') is not None else 'Google News'

        items.append({
            'title': title,
            'link': link,
            'pubDate': pub_date,
            'description': description,
            'source': source
        })
    return items

def generate_html_preview(items, output_file):
    html_content = """
    <!DOCTYPE html>
    <html lang="pt-BR">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>News Feed Preview - PLAYOUT IA</title>
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
        <style>
            :root {
                --bg: #0f172a;
                --card-bg: #1e293b;
                --text: #f8fafc;
                --text-muted: #94a3b8;
                --accent: #38bdf8;
                --border: #334155;
            }
            body {
                font-family: 'Inter', sans-serif;
                background-color: var(--bg);
                color: var(--text);
                margin: 0;
                padding: 2rem;
                display: flex;
                flex-direction: column;
                align-items: center;
            }
            header {
                text-align: center;
                margin-bottom: 3rem;
                max-width: 800px;
            }
            h1 {
                font-size: 2.5rem;
                margin-bottom: 0.5rem;
                background: linear-gradient(to right, #38bdf8, #818cf8);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            }
            .news-grid {
                display: grid;
                grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
                gap: 1.5rem;
                width: 100%;
                max-width: 1200px;
            }
            .news-card {
                background-color: var(--card-bg);
                border: 1px solid var(--border);
                border-radius: 12px;
                padding: 1.5rem;
                transition: transform 0.2s, box-shadow 0.2s;
                display: flex;
                flex-direction: column;
            }
            .news-card:hover {
                transform: translateY(-4px);
                box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
                border-color: var(--accent);
            }
            .source {
                font-size: 0.75rem;
                font-weight: 600;
                color: var(--accent);
                text-transform: uppercase;
                margin-bottom: 0.5rem;
            }
            .title {
                font-size: 1.125rem;
                font-weight: 700;
                margin-bottom: 1rem;
                line-height: 1.4;
            }
            .title a {
                color: var(--text);
                text-decoration: none;
            }
            .title a:hover {
                color: var(--accent);
            }
            .description {
                font-size: 0.875rem;
                color: var(--text-muted);
                margin-bottom: 1.5rem;
                flex-grow: 1;
            }
            .footer {
                display: flex;
                justify-content: space-between;
                align-items: center;
                font-size: 0.75rem;
                color: var(--text-muted);
                border-top: 1px solid var(--border);
                padding-top: 1rem;
            }
            .date {
                font-style: italic;
            }
        </style>
    </head>
    <body>
        <header>
            <h1>News Feed Preview</h1>
            <p>Visualização prévia das notícias raspadas do Google News RSS. Esta fonte ainda não foi adicionada ao sistema.</p>
        </header>
        <div class="news-grid">
    """

    for item in items:
        html_content += f"""
            <div class="news-card">
                <div class="source">{item['source']}</div>
                <div class="title"><a href="{item['link']}" target="_blank">{item['title']}</a></div>
                <div class="description">{item['description']}</div>
                <div class="footer">
                    <span class="date">{item['pubDate']}</span>
                </div>
            </div>
        """

    html_content += """
        </div>
    </body>
    </html>
    """

    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html_content)

if __name__ == "__main__":
    rss_file = "news_feed.xml"
    output_html = "news_preview.html"

    # Check if rss_file exists (we'll create it from the read_url_content output)
    if os.path.exists(rss_file):
        items = parse_google_news_rss(rss_file)
        generate_html_preview(items, output_html)
        print(f"Preview generated at {output_html}")
    else:
        print(f"Error: {rss_file} not found.")
