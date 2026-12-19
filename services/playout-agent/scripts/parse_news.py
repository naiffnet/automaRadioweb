import xml.etree.ElementTree as ET


def parse_rss(xml_content):
    try:
        root = ET.fromstring(xml_content)
        items = []
        for item in root.findall('.//item')[:10]: # Get top 10 news
            title = item.find('title').text if item.find('title') is not None else 'No Title'
            link = item.find('link').text if item.find('link') is not None else '#'
            pub_date = item.find('pubDate').text if item.find('pubDate') is not None else ''
            source = item.find('source').text if item.find('source') is not None else 'Google News'

            items.append({
                'title': title,
                'link': link,
                'pubDate': pub_date,
                'source': source
            })
        return items
    except Exception as e:
        return f"Error parsing XML: {e}"

if __name__ == "__main__":
    # In a real scenario, I'd read from a file or stdin
    # For this task, I will use a script to output the data to a temporary file for analysis
    pass
