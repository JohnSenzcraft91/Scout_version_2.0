import yaml
import hashlib
from datetime import datetime
import base64
import feedparser
import json
import re
import logging
from urllib.parse import urlparse, parse_qs
#from langchain_community.document_loaders import NewsURLLoader
#from lib.scoutAi.db.supabase_function import Sess
from datetime import datetime
from dateutil.tz import tzoffset, tzutc

url = "https://www.the-sun.com/money/14094886/pepsico-ceo-artificial-dyes-ban-cheetos-doritos-gatorade/?utm_source=chatgpt.com"

def extract_url(link: str) -> str:
    try:
        parsed_url = urlparse(link)
        if parsed_url.query:
            query_params = parse_qs(parsed_url.query)
            if 'url' in query_params:
                return query_params['url'][0]
        return link
    except Exception as e:
        logging.warning(f"Error extracting URL from link: {link} - {e}")
        return None
    
def load_urls(link_list):
    try:
        urls = [item['Link'] for item in link_list]
        print("\n URLs in line 17", urls)
    except json.JSONDecodeError:
        raise ValueError("Invalid JSON in results_new.json")
    except KeyError:
        raise KeyError("Missing 'Link' key")
    except Exception as e:
        raise str(e)
    return urls

    
def fetch_data(url: str) -> list:
    try:
        feed = feedparser.parse(url)
        print("\n Feed from line 42 in extract_links.py:")
        print(feed)
        if feed.bozo:  # Check for parsing errors
            print("\n Inside bozo feed in line 44")
            logging.error(f"Error parsing feed: {feed.bozo_exception}")
            return None
        else:
            print("feed.bozo has no errors")
        logging.info(f"Successfully parsed feed from {url}")
    except Exception as e:
        logging.error(f"Failed to parse data from the given URL: {e}")
        return None

    results = []
    for entry in feed.entries:
        title = entry.title
        link = entry.link
        extracted_url = extract_url(link)
        if extracted_url:
            results.append({'Title': title, 'Link': extracted_url})
        else:
            logging.warning(f"URL extraction failed for entry: {title} - Link: {link}")
    print("\nresults in line 64")

    link_list = load_urls(results)
    print("\n link_list in line 67",link_list)
    loader = NewsURLLoader(urls=link_list)
    #print("\n loader in line 70",loader)
    raw_data = loader.load()
    # Convert publish_date from datetime to string
    for doc in raw_data:
        publish_date = doc.metadata.get('publish_date')
        if isinstance(publish_date, datetime):
        # Convert datetime to string in 'YYYY-MM-DD' format
            doc.metadata['publish_date'] = publish_date.strftime('%Y-%m-%d')
    #print("\n raw data in line 70",raw_data)
    dict_data = [{"content": doc.page_content, "metadata": doc.metadata} for doc in raw_data]
    # print("\n Dict Date in line 74",dict_data)

    # Print or use the dictionary data
    #print("\n dict_data",dict_data)
    news_stage_dict = []
    for data in dict_data:
        # Convert the datetime to an ISO formatted string
        stage_data = {"content": data.get("content"), "title": data["metadata"].get("title"), "link": data["metadata"].get("link"), "author": data["metadata"].get("author"), "description": data["metadata"].get("description"), "publish_date": data["metadata"].get("publish_date")} 
        if(stage_data.get('publish_date')!=None):
            print(stage_data.get('publish_date'))
            #stage_data['publish_date'] = stage_data['publish_date'].isoformat()
        #check_data = Sess().check_duplicate_news_stage_1(stage_data["title"], stage_data["description"])
        check_data = []
        #print("\n Check data in 85")
        if(len(check_data)>0):
            print("Duplicate news", stage_data["title"])
        else:
            news_stage_dict.append(stage_data)
            # print(stage_data)
            #Sess().insert_staging_news_data(stage_data)

    return news_stage_dict

if __name__=="__main__":
    fetch_data(url)