import os
import xml.etree.ElementTree as ET


def parse_rss(file_path):
    try:
        tree = ET.parse(file_path)
        root = tree.getroot()

        items = []
        for item in root.findall('.//item'):
            title = item.find('title').text if item.find('title') is not None else "No Title"
            link = item.find('link').text if item.find('link') is not None else "#"
            pub_date = item.find('pubDate').text if item.find('pubDate') is not None else "Unknown Date"
            description = item.find('description').text if item.find('description') is not None else ""
            source = item.find('source').text if item.find('source') is not None else "Unknown Source"

            items.append({
                'title': title,
                'link': link,
                'pubDate': pub_date,
                'description': description,
                'source': source
            })

        return items[:10] # Return top 10 for preview
    except Exception as e:
        print(f"Error parsing RSS: {e}")
        return []

# The content was saved to a temporary location by the system or I can use the raw string if I had it.
# Since I used read_url_content, I'll assume I need to handle the output.
# Actually, I can just write a script that takes the content and generates an HTML preview.

def generate_preview_html(items):
    html = """
    <!DOCTYPE html>
    <html lang="pt-br">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>News Feed Preview</title>
        <style>
            body { 
                font-family: 'Inter', sans-serif; 
                background: #0f172a; 
                color: #e2e8f0; 
                padding: 2rem; 
                margin: 0;
            }
            .container { max-width: 800px; margin: 0 auto; }
            h1 { color: #38bdf8; text-align: center; margin-bottom: 2rem; }
            .news-card {
                background: rgba(30, 41, 59, 0.7);
                backdrop-filter: blur(10px);
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 12px;
                padding: 1.5rem;
                margin-bottom: 1.5rem;
                transition: transform 0.2s, box-shadow 0.2s;
            }
            .news-card:hover {
                transform: translateY(-5px);
                box-shadow: 0 10px 20px rgba(0,0,0,0.3);
                border-color: #38bdf8;
            }
            .news-title { font-size: 1.25rem; font-weight: 600; margin: 0 0 0.5rem; color: #f8fafc; }
            .news-meta { font-size: 0.875rem; color: #94a3b8; margin-bottom: 1rem; }
            .news-source { color: #38bdf8; font-weight: 500; }
            .news-description { font-size: 1rem; line-height: 1.5; color: #cbd5e1; }
            a { text-decoration: none; color: inherit; }
            .btn-preview {
                display: inline-block;
                margin-top: 1rem;
                padding: 0.5rem 1rem;
                background: #38bdf8;
                color: #0f172a;
                border-radius: 6px;
                font-weight: 600;
                transition: opacity 0.2s;
            }
            .btn-preview:hover { opacity: 0.9; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>📰 News Feed Preview</h1>
    """

    for item in items:
        html += f"""
            <div class="news-card">
                <a href="{item['link']}" target="_blank">
                    <div class="news-title">{item['title']}</div>
                    <div class="news-meta">
                        <span class="news-source">{item['source']}</span> • {item['pubDate']}
                    </div>
                    <div class="news-description">{item['description']}</div>
                    <div class="btn-preview">Read Full Story</div>
                </a>
            </div>
        """

    html += """
        </div>
    </body>
    </html>
    """
    return html

if __name__ == "__main__":
    # For extraction, I'll read the file I'm about to create with the RSS content
    rss_file = "temp_news.xml"
    # Note: I need the content from the read_url_content call in the previous turn.
    # Since I don't have it directly in a variable, I'll simulate writing it or finding it.
    if os.path.exists(rss_file):
        items = parse_rss(rss_file)
        preview_html = generate_preview_html(items)
        with open("news_preview.html", "w", encoding='utf-8') as f:
            f.write(preview_html)
        print("Preview generated at news_preview.html")
