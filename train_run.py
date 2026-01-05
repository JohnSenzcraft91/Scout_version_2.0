from newspaper import Article
from openai import AzureOpenAI
from pymilvus import connections, Collection, FieldSchema, DataType, CollectionSchema,  utility
from langchain_openai import AzureOpenAIEmbeddings
import os, json, re 
import pandas as pd
import mysql.connector
from mysql.connector import Error
from datetime import datetime
import ast

# Fields with default None
opp_payload = {
    "news_url": None,
    "news_date": None,
    "news_summary": None,
    "news_article": None,
    "news_title": None,
    "entities": None,
    "location_city": None,
    "location_state": None,
    "location_country": None,
    "size_capacity": None,
    "business unit": None,
    "channel": None,
    "organization": None,
    "industry": None,
    "contact_name": None,
    "contact_number": None,
    "contact_email": None,
    "contact_designation": None
}

# ---- Milvus Config ----
milvus_host = "13.203.230.235"
milvus_port = "19530"
collection_name = "Seigwerk"
similarity_threshold = 0.90  # Adjust based on testing

connections.connect("default", host=milvus_host, port=milvus_port)
print("Milvus Vector Database Connected. Version: ",utility.get_server_version())

# Define schema for the collection
fields = [
    FieldSchema(name="news_id", dtype=DataType.INT64, is_primary=True, auto_id=True),
    FieldSchema(name="news_embedding", dtype=DataType.FLOAT_VECTOR, dim=1536)  # OpenAI embedding size
]

# Define collection schema
schema = CollectionSchema(fields=fields, description="News embeddings for de-duplication")
collection = Collection(name=collection_name, schema=schema)

# Initialize Azure OpenAI client
client = AzureOpenAI(
    azure_endpoint="https://szc-azure-openai.openai.azure.com/",
    api_key="c9085fe1ee6f4f9e8bb27361673cff9f",
    api_version="2024-05-01-preview",
)

# Example list of URLs (replace with your list)
news_urls = [
'https://nebius.com/solutions/life-sciences-and-healthcare?utm_term=cloud%20solutions%20for%20healthcare&utm_campaign=Search_us_all_lgen_healthcare_cloud&utm_source=google&utm_medium=cpc&hsa_acc=3900112445&hsa_cam=21879204403&hsa_grp=173551460041&hsa_ad=719876778447&hsa_src=g&hsa_tgt=kwd-346228264467&hsa_kw=cloud%20solutions%20for%20healthcare&hsa_mt=p&hsa_net=adwords&hsa_ver=3&gad_source=1&gad_campaignid=21879204403&gbraid=0AAAAA-WCWHUC0HEQpTjsROC8gWOq39sFt&gclid=CjwKCAjwxfjGBhAUEiwAKWPwDoWUQZIAt-8btTf7Ao9i4D7BUCn5lW09U21vDFF0hBfAwgdMOUFUcxoC-qgQAvD_BwE',
'https://www.google.com/search?q=+SaaS+%3E+HealthTech+in+the+US&sca_esv=a7d98f205a59ae0a&rlz=1C1VDKB_enIN1151IN1152&sxsrf=AE3TifMSykEFotqsmbnqjrhR_sXFkJ7X3A%3A1759465529515&ei=OVDfaIeUH6OX4-EP7c-GOQ&ved=0ahUKEwjHlIbvl4eQAxWjyzgGHe2nIQcQ4dUDCBA&uact=5&oq=+SaaS+%3E+HealthTech+in+the+US&gs_lp=Egxnd3Mtd2l6LXNlcnAiHCBTYWFTID4gSGVhbHRoVGVjaCBpbiB0aGUgVVMyBRAhGKABSMsjUABY3iFwAngAkAEAmAHPAaAB4A6qAQYwLjEwLjK4AQPIAQD4AQH4AQKYAg6gArQPqAIQwgIHECMYJxjqAsICBxAuGCcY6gLCAhQQABiABBiRAhi0AhiKBRjqAtgBAcICBRAAGIAEwgIGEAAYFhgewgILEAAYgAQYhgMYigXCAggQABiABBiiBMICBRAAGO8FmAMJ8QUTMDf_GrVo-LoGBggBEAEYAZIHBjIuMTAuMqAH6SmyBwYwLjEwLjK4B6cPwgcKMC4xMC4zLjAuMcgHOQ&sclient=gws-wiz-serp',
'https://revealhealthtech.com/',
'https://builtin.com/articles/healthcare-technology-companies',
'https://www.holoniq.com/healthtech-unicorns',
'https://novaagri.in/',
'https://mankindag.com/',
'https://www.dhanuka.com/',
'https://ariesagro.com/',
'https://www.rallis.com/',
'https://www.godrejagrovet.com/businesses/crop-protection',
'https://www.coromandel.biz/']

# [
# 'https://www.questionpro.com/blog/real-estate-market-analysis/',
# 'https://www.sell.do/blog/conducting-real-estate-market-research-tools-and-analysis',
# 'https://www.savills.in/insight-and-opinion/'
# 'https://www.cushmanwakefield.com/en/india/insights',
# 'https://ibef.org/industry/real-estate-india',
# 'https://www.alliedmarketresearch.com/agritech-market-A128653',
# 'https://www.mordorintelligence.com/market-analysis/agritech',
# 'https://www.kenresearch.com/industry-reports/india-agritech-market',
# 'https://bisresearch.com/industry-verticals/agritech',
# 'https://www.zionmarketresearch.com/report/green-energy-market',
# 'https://www.researchnester.com/reports/green-energy-market/3366',
# 'https://www.grandviewresearch.com/industry-analysis/renewable-energy-market',
# 'https://www.deloitte.com/us/en/insights/industry/renewable-energy/renewable-energy-industry-outlook.html',
# 'https://www.coherentmarketinsights.com/market-insight/green-energy-market-4604',
# 'https://www.iea.org/reports/renewables-2023',
# 'https://www.alliedmarketresearch.com/renewable-energy-market',
# 'https://ibef.org/industry/renewable-energy-presentation',
# 'https://www.marketresearch.com/Food-Beverage-c84/',
# 'https://www.marketsandmarkets.com/food-and-beverages-market-research-6.html',
# 'https://www.industryarc.com/Research/Food-And-Beverages--Global-Market-Research-513301',
# 'https://www.mintel.com/insights/food-and-drink/',
# 'https://www.unimrkt.com/industries/food-and-beverage.php',
# 'https://www.zs.com/about/case-studies/case-study-agricultural-inputs-manufacturer-go-to-market-strategy',
# 'https://finistere.com/news/4-steps-agtech-market-success/',
# 'https://www.energy.gov/sites/prod/files/2019/03/f61/LANL_LA%20County%202008.pdf',
# 'https://www.sciencedirect.com/science/article/abs/pii/S0960148124003380',
# 'http://mergersandinquisitions.com/real-estate-financial-modeling/#:~:text=In%20real%20estate%20financial%20modeling,the%20risks%20and%20potential%20returns',
# 'https://www.thewallstreetschool.com/blog/what-is-real-estate-financial-modeling/',
# 'https://magistralconsulting.com/real-estate-financial-modeling-essentials-to-boost-your-investment-decisions/']

# ['https://www.etnownews.com/real-estate/mumbai-real-estate-arkade-developers-eyes-rs-4000-crore-topline-from-4-new-projects-in-fy26-says-cmd-amit-jain-exclusive-article-151700596']

# ['https://timesofindia.indiatimes.com/city/chandigarh/chandigarh-housing-board-plans-new-residential-projects-in-sector-54/articleshow/122383106.cms',
# 'https://www.hindustantimes.com/real-estate/lodha-developers-to-launch-rs-17-000-crore-worth-housing-projects-by-march-next-year-101753608393234.html',
# 'https://www.business-standard.com/companies/news/emaar-india-to-invest-rs-1-600-cr-on-new-housing-project-in-gurugram-125012600211_1.html',
# 'https://timesofindia.indiatimes.com/business/india-business/godrej-properties-to-launch-housing-projects-worth-rs-40000-cr-in-fy26-targets-20-growth-in-sales-bookings/articleshow/121077455.cms',
# 'https://timesofindia.indiatimes.com/city/kolkata/105-jump-in-residential-project-launches-in-h1-25/articleshow/122842958.cms',
# 'https://timesofindia.indiatimes.com/business/india-business/white-lotus-group-to-invest-rs-700-crore-in-new-housing-projects-in-bengaluru/articleshow/120896592.cms',
# 'https://www.thehindubusinessline.com/news/real-estate/prestige-group-to-launch-housing-projects-worth-42000-cr-in-fy26/article69644804.ece',
# 'https://www.newsonprojects.com/news/birla-estates-announces-5000-crore-housing-project-in-gurugram',
# 'https://www.newsonprojects.com/news/brigade-group-launches-latest-residential-offering-morgan-heights-in-chennai',
# 'https://www.newsonprojects.com/news/casagrand-launches-spanish-themed-residential-community-in-chennai',
# 'https://www.indiainfoline.com/news/business/nbcc-secures-82-crore-lokpal-renovation-project',
# 'https://www.commercialdesignindia.com/insights/list-of-ongoing-and-upcoming-construction-projects-and-tenders-in-india ',
# 'https://moneytreerealty.com/blog/upcoming-real-estate-projects-to-watch-in-2025',
# 'https://www.business-standard.com/content/press-releases-ani/hippo-homes-launches-new-store-in-greater-noida-124071300624_1.html',
# 'https://www.constructionweekonline.in/business/home-building-retailer-ibo-expands-footprint-into-hyderabad',
# 'https://www.indiaretailing.com/2025/04/21/upcoming-malls-in-india-slated-for-launch-in-2025-26/']

# ['https://news.google.com/rss/articles/CBMihgFBVV95cUxOT3NZSF9wUlVzUFF0Z2EwbGRHMExrXzBTSS1Odk15R1ZXdm9pcjJFa2duQjVTbllMOEw3Z3B1bE5yRjVLMU0tWGZuUWlUNUNzbUlreldSR1ZnSUwtRnNIbXlGbEU4S0Y4bU56NDlQc0gzOU5TcG13cmRUNTlUbEVQMkFoYTdrZw?oc=5']

#['https://www.business-standard.com/companies/news/itc-eyes-opportunity-to-create-category-with-new-biscuit-launch-124080701358_1.html']

# ['https://www.allrecipes.com/hersheys-reeses-chocolate-bark-8753969?utm_source=chatgpt.com',
            #  'https://www.southernliving.com/hostess-packaging-change-8763311?utm_source=chatgpt.com']


# ["https://www.foodnavigator.com/Article/2024/03/11/cadbury-australia-introduces-reduced-plastic-packaging-for-easter-specials/?utm_source=chatgpt.com",
# "https://www.packagingnews.co.uk/news/materials/corrugated/ds-smith-fibre-based-packs-easter-26-03-2024?utm_source=chatgpt.com",
# "https://www.confectionerynews.com/Article/2024/04/22/british-chocolate-brand-introduces-new-paper-flow-wrap-for-bars/?utm_source=chatgpt.com",
# "https://www.foodandwine.com/khloe-kardashian-protein-popcorn-khloud-11719265?utm_source=chatgpt.com",
# "https://www.foodnavigator.com/Article/2024/07/31/how-bakery-and-snack-brands-are-leading-the-way-in-sustainable-packaging/?utm_source=chatgpt.com",
# "https://www.thescottishsun.co.uk/money/14692527/major-change-iconic-chocolate-rare-aero-bubbleless/?utm_source=chatgpt.com",
# "https://www.morde.com/press-release/new-brand-identity?utm_source=chatgpt.com",
# "https://www.the-sun.com/money/14094886/pepsico-ceo-artificial-dyes-ban-cheetos-doritos-gatorade/?utm_source=chatgpt.com",
# "https://ethicalmarketingnews.com/ferrero-updates-on-its-2025-packaging-commitment",
# "https://www.nestle.co.uk/en-gb/media/pressreleases/confectionery-packaging-innovation",
# "https://www.mondelezinternational.com/united-kingdom/news/mdlz-launches-cadbury-dairy-milk-packaging-in-uk-using-certified-recycled-plastic/",
# "https://www.theguardian.com/business/2024/oct/09/nestle-tests-paper-container-for-quality-street-plastic-tub-christmas",
# "https://www.nisshametallizing.com/en/breaking-news-sustainable-snacking-revolution",
# "https://www.packagingstrategies.com/articles/105305-sustainable-snack-packaging-makes-huge-strides",
# "https://sustainabilitymag.com/articles/kp-snacks-commitment-to-reduce-plastic-packaging",
# "https://www.southernliving.com/hostess-packaging-change-8763311?utm_source=chatgpt.com"]


# Function to extract news data
def extract_news_data(urls):
    news_data_list = []

    for url in urls:
        article_data = opp_payload.copy()
        try:
            article = Article(url)
            article.download()
            article.parse()

            article_data["news_url"] = url
            print("URL",article_data["news_url"])
            article_data["news_date"] = article.publish_date.isoformat() if article.publish_date else None
            article_data["news_article"] = article.text
            print("article_data[news_article]",article_data['news_article'])
            print("length",len(article_data['news_article']))
            article_data["news_title"] = article.title
            # print("\n article_data")

        except Exception as e:
            print(f"Failed to process {url}: {e}")

        news_data_list.append(article_data)

    return news_data_list

def calculate_summary_length(news_data_list):
    for item in news_data_list:
        article_text = item.get('news_article')
        word_count = 0
        if article_text:
            print('len(article_text.split())',len(article_text.split()))
            word_count = len(article_text.split())

            if word_count < 100:
                summary_len = 0
            elif 100 < word_count <= 300:
                summary_len = word_count // 2
            else:
                summary_len = 200
        else:
            summary_len = 0  # Default if no article text
        item['summary_length'] = summary_len
        item['article_length'] = word_count
    return news_data_list

def summarize_news_article(news_data_list):
    # Create AzureOpenAI client
    client = AzureOpenAI(
        azure_endpoint="https://szc-azure-openai.openai.azure.com/",
        api_key="c9085fe1ee6f4f9e8bb27361673cff9f",
        api_version="2024-05-01-preview",
    )

    for item in news_data_list:
        article_text = item.get("news_article", "")
        summary_len = item.get("summary_length", 0)

        if not article_text:
            item["news_summary"] = None
            continue

        if summary_len == 0:
            # Keep full article as summary
            item["news_summary"] = article_text
            continue

        # Prepare dynamic prompt for summarization
        prompt = f"""
Summarize the following news article in approximately {summary_len} words:

{article_text}
"""

        try:
            response = client.chat.completions.create(
                model="gpt4odeployment",  # <-- your Azure model deployment name
                messages=[
                    {"role": "system", "content": "You are inside sales agent, trying to find out best sales opportunities from news items."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                top_p=0.95,
            )

            summary_text = response.choices[0].message.content.strip()
            item["news_summary"] = summary_text

            

        except Exception as e:
            print(f"Failed to summarize article for URL {item.get('news_url')}: {e}")
            item["news_summary"] = None
    return news_data_list

# ---- Helper: Get Embedding ----
def get_embedding(text: str):
    """Generate embeddings using Azure OpenAI's text-embedding model."""
    # ---- Azure OpenAI Embeddings Config ----
    embeddings = AzureOpenAIEmbeddings(
        azure_deployment="text_embedding",
        model="text-embedding-ada-002",
        azure_endpoint="https://szc-azure-openai.openai.azure.com/",
        api_key="c9085fe1ee6f4f9e8bb27361673cff9f",  # Consider using environment variables for sensitive keys
        api_version="2023-03-15-preview")

    return embeddings.embed_query(text)

# ---- Helper: Check for Duplicate ----
def is_duplicate(vector):
    # Check if collection is empty
    if collection.num_entities == 0:
        return False  # If no entities, the vector is unique

    # Perform similarity search
    results = collection.search(
        data=[vector],
        anns_field="news_embedding",
        param={"metric_type": "COSINE", "params": {"nprobe": 10}},  # You can adjust nprobe for more accurate results
        limit=1,
        output_fields=["news_id"]
    )

    if not results or not results[0]:
        return False  # No similar vectors, so it's unique

    top_score = results[0][0].score
    print(top_score)
    print(f"Top similarity score: {top_score:.4f}")
    
    # If the top similarity score exceeds the threshold, consider it a duplicate
    return top_score >= similarity_threshold

# ---- Ingest News Item ----
def ingest_news_items(opp_payload_list):
    unique_items = []

    for item in opp_payload_list:
        title = item.get("news_title", "")
        summary = item.get("news_summary", "")
        if not title and not summary:
            continue  # Skip items with no content

        combined_text = f"{title}. {summary}"
        embedding = get_embedding(combined_text)
        
        if is_duplicate(embedding):
            print(f"Duplicate found. Skipping: {title[:60]}...")
            continue

        # Insert into Milvus with auto_id
        collection.insert([[embedding]])
        print(f"Inserted unique news: {title[:60]}...")
        unique_items.append(item)

    return unique_items

def get_or_create_organization(company_name: str) -> int:
    try:
        # Connect to DB
        connection = mysql.connector.connect(
            host='db-senzcraft-dev.mysql.database.azure.com',
            database='db_projectx',
            user='scoutadmin',
            password='1@scout2345'
        )
        cursor = connection.cursor()

        # Step 1: Check for existing entry
        cursor.execute("""
            SELECT opportunity_org_id 
            FROM db_projectx.t_scout_opportunity_organization 
            WHERE LOWER(opportunity_org_name) = LOWER(%s) LIMIT 1
        """, (company_name,))
        result = cursor.fetchone()

        if result:
            print(f"Found existing organization: {company_name} → ID: {result[0]}")
            return result[0]
        print("Company name not found in Master Data. Creating new entry!!")
        # Step 2: Ask GPT for proper name and sector
        prompt = f"""
        Provide a valid Python dictionary with keys 'opportunity_org_name' and 'opportunity_org_sector'
        for the company: "{company_name}". Do NOT include any explanation or formatting.

        Example:
        {{'opportunity_org_name': 'Infosys Limited', 'opportunity_org_sector': 'Information Technology'}}
        """

        response = client.chat.completions.create(
            model="gpt4odeployment",
            messages=[
                {"role": "system", "content": "You are a business intelligence assistant."},
                {"role": "user", "content": prompt}
            ],
            temperature=0,
        )

        gpt_text = response.choices[0].message.content.strip()

        try:
            org_info = ast.literal_eval(gpt_text)
            org_name = org_info.get("opportunity_org_name", company_name)
            org_sector = org_info.get("opportunity_org_sector", "General")
        except (ValueError, SyntaxError) as parse_err:
            print(f"Parsing error: {parse_err}")
            print(f"GPT returned: {gpt_text}")
            return None

        # Step 3: Insert into DB
        insert_query = """
        INSERT INTO db_projectx.t_scout_opportunity_organization
            (opportunity_org_name, opportunity_org_sector, created_by, created_on, is_active)
        VALUES (%s, %s, %s, %s, %s)
        """
        created_on = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
        cursor.execute(insert_query, (org_name, org_sector, 'system', created_on, 1))
        connection.commit()

        new_id = cursor.lastrowid
        print(f"Inserted new organization: {org_name} → ID: {new_id}")
        return new_id

    except Error as e:
        print(f"Database error: {e}")
        return None
    except Exception as e:
        print(f"Unexpected error: {e}")
        return None
    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()

def get_headquarters_info(company_name: str) -> dict:
    try:
        prompt = f"""
        Provide a valid Python dictionary with the headquarters location of the company: "{company_name}".
        The dictionary should include only the following keys:
        - 'organization_city': name of the city where the headquarters is located
        - 'organization_state': name of the state or province (if applicable)
        - 'organization_country': country name

        Example:
        {{
            "organization_city": "Bengaluru",
            "organization_state": "Karnataka",
            "organization_country": "India"
        }}

        Do not include any explanations, preamble, or extra keys. Only return a valid Python dictionary.
        """

        response = client.chat.completions.create(
            model="gpt4odeployment",
            messages=[
                {"role": "system", "content": "You are a business intelligence assistant."},
                {"role": "user", "content": prompt}
            ],
            temperature=0,
        )

        gpt_text = response.choices[0].message.content.strip()

        # Strip markdown code block if present
        if gpt_text.startswith("```"):
            gpt_text = re.sub(r"^```(?:python)?\s*|\s*```$", "", gpt_text.strip())

        try:
            location_info = ast.literal_eval(gpt_text)
            return location_info
        except (ValueError, SyntaxError) as parse_err:
            print(f"Parsing error: {parse_err}")
            print(f"GPT returned: {gpt_text}")
            return {}
    except Error as e:
        print(f"Database or connection error: {e}")
        return {}
    except Exception as e:
        print(f"Unexpected error: {e}")
        return {}

def enrich_news_with_extracted_fields(opp_payload_list):
    enriched_list = []

    for item in opp_payload_list:
        news_article = item.get("news_article")
        if not news_article:
            enriched_list.append(item)
            continue

        try:
            # System prompt tailored to your required fields
            system_prompt = """
            You are inside sales agent, trying to find out best sales opportunities from news items. From the detected opportunities', extract structured data. 
            Given a news article, extract the following fields if available:
                - organization
                - industry
                - organization_city is city name where the main head quarters of the organization is located
                - organization_state is the state name or province name where the main head quarters of the organization is located
                - orgaization_country is the country name where the main head quarters of the organization is located
                - contact_name of the person who is making this announcement on behalf of the organization
                - contact_designation of the same person and it must be only 1-3 words...choose the most accurate words
                - contact_email of the same person
                - contact_number of the same person
                - location_city is the city if mentioned in the article
                - location_state is the state if mentioned in the article
                - location_country is the country if mentioned in the article
                - size_capacity (any numbers or estimates of size or production capacity)
                - entities (list of named entities and keep a maximum of 4 entities. )  
                - opportunity_type should be something relevant such as Facility Launch,Investment,Partnership,Project Launch,Policy,Contract,Order,Expansion and must be a sting of 1-3 words and not a dictionary type
                - business_unit for which the opportunity_type is more relevant for. If it is about new product launch, suitable for Sales or Marketing accordingly. If it is about product launch, R&D unit etc. 
                
            The response should be a valid python dictionary object containing only the keys that have values as strings. Do not keep values as list.

            Do not include a preamble or explanation, just the dictionary object. All the extracted fields must be a string and not a list.
            """

            response = client.chat.completions.create(
                model="gpt4odeployment",  # Replace with your Azure OpenAI deployment name
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": news_article}
                ],
                temperature=0.1,
                top_p=0.95,
            )

            ai_response = response.choices[0].message.content.strip()
            # Remove ```python and ``` using regex or replace
            clean_str = re.sub(r"```.*?\n", "", ai_response).replace("```", "").strip()
            # Now convert to dict
            ai_response = json.loads(clean_str)

            print("ai_response", ai_response)
            print(type(ai_response))

            # Merge relevant values from ai_response into opp_payload
            if "opportunity_type" in ai_response:
                item["opportunity_type"] = ai_response["opportunity_type"]

            if "industry" in ai_response:
                item["industry"] = ai_response["industry"]
            
            if "business_unit" in ai_response:
                item["business_unit"] = ai_response["business_unit"]    
            
            if "entities" in ai_response:
                item["entities"] = ai_response["entities"]

            if "location_city" in ai_response:
                item["location_city"] = ai_response["location_city"]

            if "location_state" in ai_response:
                item["location_state"] = ai_response["location_state"]

            if "location_country" in ai_response:
                item["location_country"] = ai_response["location_country"]

            if "size_capacity" in ai_response:
                item["size_capacity"] = ai_response["size_capacity"]

            if "organization" in ai_response:
                item["organization"] = ai_response["organization"]
                item["opportunity_org_id"] = get_or_create_organization(ai_response["organization"])
                item["organization_city"] = get_headquarters_info(ai_response["organization"])['organization_city']
                item["organization_state"] = get_headquarters_info(ai_response["organization"])['organization_state']
                item["organization_country"] = get_headquarters_info(ai_response["organization"])['organization_country']


            if "industry" in ai_response:
                item["industry"] = ai_response["industry"]

            if "contact_name" in ai_response:
                item["contact_name"] = ai_response["contact_name"]

            if "contact_number" in ai_response:
                item["contact_number"] = ai_response["contact_number"]

            if "contact_email" in ai_response:
                item["contact_email"] = ai_response["contact_email"]

            if "contact_designation" in ai_response:
                item["contact_designation"] = ai_response["contact_designation"]


        except Exception as e:
            print(f"Error processing article titled '{item.get('news_title', '')}': {e}")

        enriched_list.append(item)

    print("\n\n enrich_list", enriched_list)
    return enriched_list

def insert_opportunity_data(news_data):
    try:
        # Database connection parameters
        connection = mysql.connector.connect(
            host='db-senzcraft-dev.mysql.database.azure.com',
            database='db_projectx',
            user='scoutadmin',
            password='1@scout2345'
        )

        if connection.is_connected():
            cursor = connection.cursor()

            # SQL INSERT statement
            insert_query = """
                INSERT INTO db_projectx.t_scout_opportunity_detail (
                opportunity_id, opportunity_source, opportunity_summary, identified_date, entities, 
                location_city, opportunity_type, size_capacity, business_unit, opportunity_channel, 
                opportunity_status, reject_reason, alert_id, status_id, opportunity_org_id, 
                location_state, location_country, organization_city, organization_state, organization_country, 
                industry, contact_name, contact_number, contact_email, contact_designation
                ) VALUES (
                %s, %s, %s, %s, %s, 
                %s, %s, %s, %s, %s, 
                %s, %s, %s, %s, %s, 
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s)"""
                

            # Loop through the list of news_data dictionaries
            for data in news_data:

                # Handle entities properly
                entities_list = data.get('entities', [])
                if isinstance(entities_list, list):
                    entities = ", ".join(entities_list)
                else:
                    entities = entities_list

                

                # Map the fields from the dictionary to the database columns
                opportunity_id = None  # As per your example, we'll set this as None
                organization_city = data.get('organization_city', None)
                organization_state = data.get('organization_state', None)
                organization_country = data.get('organization_country', None)
                contact_name = data.get('contact_name', None)
                
                contact_number = data.get('contact_number', None)
                contact_email = data.get('contact_email', None)
                contact_designation = data.get('contact_designation', None)
                opportunity_source = data.get('news_url', None)
                opportunity_summary = data.get('news_summary', None)
                
                industry = data.get('industry', None)
                identified_date = data.get('news_date', None)
                entities = data.get('entities', [])  # Join entities with commas
                location_city = data.get('location_city', None)
                opportunity_type = data.get('opportunity_type', None)
                
                size_capacity = data.get('size_capacity', None)
                business_unit = data.get('business unit', None)
                opportunity_channel = 'Internet'
                opportunity_status = 'New'  # Since this is the value in the data
                reject_reason = None
                
                alert_id = None
                status_id = 1  # As per  example
                opportunity_org_id = data.get("opportunity_org_id", None)  # As per example
                location_state = data.get('location_state', None)
                location_country = data.get('location_country', None)
            
                # Data values to be inserted into the database
                data_values = (
                    opportunity_id, opportunity_source, opportunity_summary, identified_date, 
                entities, location_city, opportunity_type, size_capacity, business_unit, 
                opportunity_channel, opportunity_status, reject_reason, alert_id, 
                status_id, opportunity_org_id, location_state, location_country,organization_city, 
                organization_state, organization_country, industry, contact_name, contact_number ,contact_email, 
                contact_designation
                )

                # Execute the query
                cursor.execute(insert_query, data_values)
            
            # Commit the changes after the loop
            connection.commit()
            print("Data inserted successfully into t_scout_opportunity_detail table")

    except Error as e:
        print(f"Error: {e}")

    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()
            print("MySQL connection closed")

# Run the extraction
news_info = extract_news_data(news_urls)
print("\n Step 1: Data Extraction from Payload: Completed")
updated_news_info = calculate_summary_length(news_info)
print("\n Step 2: Updation Completed")
summarized_news_info = summarize_news_article(updated_news_info)
print("\n Step 3: Summary Generation from GPT: Completed")
unique_news_info = ingest_news_items(summarized_news_info)
print("\n Step 4: De-duplication Completed")
print("No. of unique news items", len(unique_news_info))
if unique_news_info:
    news_data_list = enrich_news_with_extracted_fields(unique_news_info)
    print("\n Step 5: Other Entity Extraction Completed")

    # Create a DataFrame from the list of dictionaries
    df = pd.DataFrame(news_data_list)

    # Convert list-type columns to string (e.g., 'entities') so they can be written cleanly
    for column in df.columns:
        df[column] = df[column].apply(lambda x: ', '.join(x) if isinstance(x, list) else x)

    # Save to Excel
    output_filename = "news_data.xlsx"
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_filename = f"news_data_{timestamp}.xlsx"
    df.to_excel(output_filename, index=False)

    print(f"Excel file '{output_filename}' has been saved.")

    final_payload = insert_opportunity_data(news_data_list)

# # Print the results
# for news in data:
#     print("\n\n",news)
    print("\n\n", final_payload)
