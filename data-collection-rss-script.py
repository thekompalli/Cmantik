import feedparser
import requests
from bs4 import BeautifulSoup
import json
from time import sleep

vsd_feeds = {
    'people': 'https://vsd.fr/actu-people/feed/',
    'tv': 'https://vsd.fr/tele/feed/',
    'societe': 'https://vsd.fr/societe/feed/',
    'culture': 'https://vsd.fr/culture/feed/',
    'loisirs': 'https://vsd.fr/loisirs/feed/'
}

public_feeds = {
    'latest': 'https://www.public.fr/dernieres-actualites/feed',
    'people': 'https://www.public.fr/people/feed',
    'tv': 'https://www.public.fr/tele/feed',
    'crime': 'https://www.public.fr/faits-divers/feed',
    'lifestyle': 'https://www.public.fr/lifestyle/feed'
}

def fetch_full_article(url):
    """Grab the full article from URL"""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'fr-FR,fr;q=0.9',
        'Connection': 'keep-alive',
    }
    
    for attempt in range(3):
        try:
            resp = requests.get(url, headers=headers, timeout=15)
            resp.raise_for_status()
            
            soup = BeautifulSoup(resp.content, 'html.parser')
            
            # Clean up the page
            for tag in soup(['script', 'style', 'nav', 'header', 'footer', 'aside']):
                tag.decompose()
            
            content = None
            
            # Try article tag first
            article = soup.find('article')
            if article:
                paras = article.find_all(['p', 'h2', 'h3'])
                content = '\n\n'.join([p.get_text(' ', strip=True) for p in paras])
            
            # Try common content divs
            if not content or len(content) < 500:
                for selector in ['.article-body', '.entry-content', '.post-content', 
                               '.article-content', '.content-area', 'main']:
                    elem = soup.select_one(selector)
                    if elem:
                        paras = elem.find_all(['p', 'h2', 'h3'])
                        text = '\n\n'.join([p.get_text(' ', strip=True) for p in paras])
                        if len(text) > len(content or ''):
                            content = text
            
            # Last, get all paragraphs
            if not content or len(content) < 500:
                body = soup.find('body')
                if body:
                    paras = body.find_all('p')
                    long_paras = [p.get_text(' ', strip=True) for p in paras 
                                 if len(p.get_text(strip=True)) > 40]
                    content = '\n\n'.join(long_paras)
            
            if content and len(content) > 300:
                return content
                
        except Exception as e:
            if attempt == 2:
                print(f"    Error: {str(e)[:60]}")
            sleep(2)
    
    return None


def scrape_feed(feed_url, category, max_articles=25):
    """Pull articles from one feed"""
    print(f"\n{category.upper()}")
    print("-" * 50)
    
    try:
        feed = feedparser.parse(feed_url)
    except:
        print("  Failed to parse feed")
        return []
    
    articles = []
    success = 0
    failed = 0
    
    for idx, entry in enumerate(feed.entries[:max_articles], 1):
        url = entry.get('link')
        if not url:
            continue
            
        title = entry.get('title', 'Untitled')
        print(f"  [{idx}/{max_articles}] {title[:50]}...")
        
        full_text = fetch_full_article(url)
        
        if full_text and len(full_text) > 500:
            success += 1
            print(f"      OK - {len(full_text)} chars")
        else:
            failed += 1
            full_text = entry.get('summary', entry.get('description', ''))
            print(f"      SUMMARY - {len(full_text)} chars")
        
        articles.append({
            'title': title,
            'url': url,
            'content': full_text,
            'category': category,
            'published': entry.get('published', ''),
            'author': entry.get('author', '')
        })
        
        sleep(1.5)
    
    print(f"  Success: {success}, Failed: {failed}")
    return articles


def scrape_site(feeds, site_name):
    """Scrape all feeds for one site"""
    print(f"\n{'='*60}")
    print(f"SCRAPING {site_name.upper()}")
    print(f"{'='*60}")
    
    all_articles = []
    seen_urls = set()
    
    for cat, feed_url in feeds.items():
        articles = scrape_feed(feed_url, cat, max_articles=25)
        
        for article in articles:
            if article['url'] not in seen_urls:
                article['source'] = site_name
                all_articles.append(article)
                seen_urls.add(article['url'])
    
    return all_articles


def save_results(articles, filename):
    """Save and show stats"""
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(articles, f, ensure_ascii=False, indent=2)
    
    total_chars = sum(len(a['content']) for a in articles)
    full_content = sum(1 for a in articles if len(a['content']) > 500)
    
    print(f"\n{'-'*60}")
    print(f"Total: {len(articles)} articles")
    print(f"Content: {total_chars:,} chars")
    print(f"Average: {total_chars // len(articles):,} chars/article")
    print(f"Full content: {full_content}/{len(articles)}")
    print(f"Saved to: {filename}")
    print(f"{'-'*60}")


def main():
    print("\nFrench Gossip Scraper")
    print("VSD + Public.fr")
    
    vsd_articles = scrape_site(vsd_feeds, 'vsd')
    save_results(vsd_articles, 'vsd_articles.json')
    
    print("\n\n")
    sleep(3) 
    

    public_articles = scrape_site(public_feeds, 'public')
    save_results(public_articles, 'public_articles.json')
    
    total = len(vsd_articles) + len(public_articles)
    print(f"\n{'='*60}")
    print(f"DONE - {total} total articles")
    print(f"  VSD: {len(vsd_articles)} articles")
    print(f"  Public: {len(public_articles)} articles")
    print(f"{'='*60}\n")


if __name__ == '__main__':
    main()