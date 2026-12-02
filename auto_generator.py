import os
import json
import time
import zipfile
import requests
from datetime import datetime

# 1. إعداد المفاتيح (GITHUB_TOKEN يتوفر تلقائياً داخل GitHub Actions)
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN")
GUMROAD_ACCESS_TOKEN = os.environ.get("GUMROAD_ACCESS_TOKEN")

# 2. تحديد القوالب الستة المطلوبة يومياً
TODAY_DATE = datetime.now().strftime("%Y-%m-%d")
DAILY_BATCH = [
    {
        "category": "saas",
        "type_instruction": "Modern AI SaaS landing page with pricing table, interactive feature cards, and dark Bento Grid aesthetic."
    },
    {
        "category": "saas",
        "type_instruction": "AI productivity tool or AI agent platform landing page with sleek UI mockups, waitlist/CTA, and clean typography."
    },
    {
        "category": "saas",
        "type_instruction": "AI creative studio (image, video, or audio generation) landing page with showcase gallery and modern gradients."
    },
    {
        "category": "portfolio",
        "type_instruction": "Minimalist, high-end creative developer or designer Bento Grid portfolio with project cards and smooth layout."
    },
    {
        "category": "experimental",
        "type_instruction": "Quirky, eccentric, avant-garde web template (e.g., neo-brutalism, retro OS 95, cyber-y2k, or unconventional interactive layout)."
    },
    {
        "category": "trending",
        "type_instruction": f"Web template inspired by the hottest tech, design, or digital product trends around {TODAY_DATE}."
    }
]

def generate_single_template(spec, existing_titles):
    prompt = f"""
    Create a complete, responsive single-page HTML/CSS web template.
    Design Direction: {spec['type_instruction']}
    Avoid duplicating any of these existing titles: {existing_titles}

    Return ONLY a valid JSON object with these exact keys (no markdown formatting):
    {{
      "title": "Short catchy English title",
      "slug": "unique-kebab-case-folder-name",
      "category": "{spec['category']}",
      "price": 29,
      "description": "Two-sentence compelling English sales description",
      "tags": ["HTML/CSS", "Responsive", "{spec['category'].capitalize()}"],
      "html_code": "Full valid index.html code linking to style.css",
      "css_code": "Full modern style.css code"
    }}
    """
    
    response = requests.post(
        url="https://azure.com",
        headers={
            "Authorization": f"Bearer {GITHUB_TOKEN}",
            "Content-Type": "application/json"
        },
        json={
            "model": "gpt-4o",
            "messages": [
                {"role": "system", "content": "You are an expert UI/UX web developer. Output ONLY raw valid JSON without markdown code fences."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7
        },
        timeout=120
    )
    
    response.raise_for_status()
    result_text = response.json()["choices"][0]["message"]["content"].strip()
    
    if result_text.startswith("```json"):
        result_text = result_text[7:]
    if result_text.startswith("```"):
        result_text = result_text[3:]
    if result_text.endswith("```"):
        result_text = result_text[:-3]
    
    data = json.loads(result_text.strip())

    slug = f"{data['slug']}-{int(time.time())}"
    demo_dir = f"templates/{slug}"
    zip_dir = "ready_to_upload"
    os.makedirs(demo_dir, exist_ok=True)
    os.makedirs(zip_dir, exist_ok=True)

    with open(f"{demo_dir}/index.html", "w", encoding="utf-8") as f:
        f.write(data["html_code"])
    with open(f"{demo_dir}/style.css", "w", encoding="utf-8") as f:
        f.write(data["css_code"])
    with open(f"{demo_dir}/README.txt", "w", encoding="utf-8") as f:
        f.write(f"# {data['title']}\n\n1. Extract the ZIP.\n2. Open index.html in your browser.\n3. Customize text and colors easily.\n\n© Atwinner.ui")

    zip_path = f"{zip_dir}/{slug}.zip"
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for file_name in ["index.html", "style.css", "README.txt"]:
            zipf.write(f"{demo_dir}/{file_name}", arcname=f"{slug}/{file_name}")

    return {
        "title": data["title"],
        "category": spec["category"],
        "price": data.get("price", 29),
        "description": data["description"],
        "tags": data["tags"],
        "demoUrl": f"{demo_dir}/index.html",
        "buyUrl": "https://gumroad.com"
    }

def generate_daily_batch():
    if os.path.exists("templates.json"):
        with open("templates.json", "r", encoding="utf-8") as f:
            templates = json.load(f)
    else:
        templates = []

    for index, spec in enumerate(DAILY_BATCH, start=1):
        try:
            print(f"[{index}/6] Generating {spec['category']} template...")
            existing_titles = [t["title"] for t in templates]
            new_item = generate_single_template(spec, existing_titles)
            
            new_item["id"] = len(templates) + 1
            new_item["previewClass"] = f"preview-{(len(templates) % 3) + 1}"
            templates.append(new_item)
            
            with open("templates.json", "w", encoding="utf-8") as f:
                json.dump(templates, f, indent=2, ensure_ascii=False)
                
            time.sleep(6)
        except Exception as e:
            print(f"Error generating template {index} ({spec['category']}): {e}")

def sync_gumroad_links():
    if not GUMROAD_ACCESS_TOKEN or not os.path.exists("templates.json"):
        return
    try:
        res = requests.get("https://gumroad.com", params={"access_token": GUMROAD_ACCESS_TOKEN}, timeout=30)
        if res.status_code != 200:
            print("Failed to fetch Gumroad products:", res.text)
            return

        products = res.json().get("products", [])
        with open("templates.json", "r", encoding="utf-8") as f:
            templates = json.load(f)

        updated = False
        for prod in products:
            if not prod.get("published"):
                continue
            for t in templates:
                if prod["name"].strip().lower() == t["title"].strip().lower():
                    new_url = f"{prod['short_url']}?wanted=true"
                    if t["buyUrl"] != new_url:
                        t["buyUrl"] = new_url
                        t["price"] = int(prod["price"] / 100)
                        updated = True

        if updated:
            with open("templates.json", "w", encoding="utf-8") as f:
                json.dump(templates, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"Skipping Gumroad sync due to error: {e}")

if __name__ == "__main__":
    sync_gumroad_links()
    generate_daily_batch()