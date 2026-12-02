import random
import os
import json
import time
import zipfile
import requests
from datetime import datetime

GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
GUMROAD_ACCESS_TOKEN = os.environ.get("GUMROAD_ACCESS_TOKEN")

TODAY_DATE = datetime.now().strftime("%Y-%m-%d")
DAILY_BATCH = [
    {"category": "saas", "type_instruction": "Modern AI SaaS landing page with pricing table, feature cards, and dark Bento Grid aesthetic."},
    {"category": "saas", "type_instruction": "AI productivity tool or AI agent platform landing page with UI mockups and clean typography."},
    {"category": "saas", "type_instruction": "AI creative studio (image, video, or audio generation) landing page with showcase gallery."},
    {"category": "portfolio", "type_instruction": "Minimalist creative developer or designer Bento Grid portfolio with project cards."},
    {"category": "experimental", "type_instruction": "Quirky, eccentric, avant-garde web template (neo-brutalism, retro OS 95, or cyber-y2k)."},
    {"category": "trending", "type_instruction": f"Web template inspired by the hottest tech or design trends around {TODAY_DATE}."}
]

def ask_ai(system_msg, user_msg):
    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY is missing")

    url = "https://api.groq.com/openai/v1/chat/completions"

    for attempt in range(6):
        response = requests.post(
            url,
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "openai/gpt-oss-20b",
                "messages": [
                    {"role": "system", "content": system_msg},
                    {"role": "user", "content": user_msg}
                ],
                "temperature": 0.7,
                "max_completion_tokens": 3000
            },
            timeout=120
        )

        if response.status_code == 429:
            retry_after = response.headers.get("Retry-After")

            try:
                wait = float(retry_after) if retry_after else 30 * (attempt + 1)
            except ValueError:
                wait = 30 * (attempt + 1)

            wait = min(wait, 180)

            print(
                f"Groq rate limit reached. "
                f"Retry {attempt + 1}/6 after {wait} seconds."
            )

            if attempt == 5:
                response.raise_for_status()

            time.sleep(wait + random.uniform(1, 5))
            continue

        if response.status_code != 200:
            raise RuntimeError(
                f"Groq API Error {response.status_code}: "
                f"{response.text[:1000]}"
            )

        data = response.json()
        content = data["choices"][0]["message"]["content"]

        if not content or not content.strip():
            raise RuntimeError("Groq returned empty content")

        return content.strip()

    raise RuntimeError("Groq retries exhausted")

def generate_single_template(spec, existing_titles):
    # الخطوة 1: توليد البيانات التعريفية فقط بصيغة JSON خفيفة ومضمونة
    meta_prompt = f"""
    Invent a unique web template concept.
    Direction: {spec['type_instruction']}
    Do NOT use any of these titles: {existing_titles}
    Return ONLY a valid JSON object with these keys:
    {{
      "title": "Short catchy English title (2-4 words)",
      "slug": "kebab-case-name",
      "price": 29,
      "description": "Two-sentence compelling English sales description.",
      "tags": ["HTML/CSS", "Responsive", "{spec['category'].capitalize()}"]
    }}
    """
    meta_raw = ask_ai("Output ONLY raw valid JSON.", meta_prompt)
    meta = json.loads(clean_code_fences(meta_raw))

    # الخطوة 2: توليد كود الموقع الكامل (HTML + CSS مدمج) مباشرة بدون قيود JSON
    code_prompt = f"""
    Build a complete, stunning, responsive single-file HTML5 landing page (with embedded <style> CSS inside <head>) for:
    Title: {meta['title']}
    Concept: {meta['description']}
    Style Direction: {spec['type_instruction']}
    Include modern typography, responsive grid/flexbox layout, hover animations, hero section, features, and footer.
    Output ONLY the complete HTML code starting with <!DOCTYPE html>.
    """
    html_raw = ask_ai("You are a world-class frontend designer. Output ONLY raw HTML code.", code_prompt)
    html_code = clean_code_fences(html_raw)

    slug = f"{meta['slug']}-{int(time.time())}"
    demo_dir = f"templates/{slug}"
    zip_dir = "ready_to_upload"
    os.makedirs(demo_dir, exist_ok=True)
    os.makedirs(zip_dir, exist_ok=True)

    with open(f"{demo_dir}/index.html", "w", encoding="utf-8") as f:
        f.write(html_code)
    with open(f"{demo_dir}/README.txt", "w", encoding="utf-8") as f:
        f.write(f"# {meta['title']}\n\n1. Extract the ZIP.\n2. Open index.html in your browser or code editor.\n3. Customize text and colors easily.\n\n© Atwinner.ui")

    zip_path = f"{zip_dir}/{slug}.zip"
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for file_name in ["index.html", "README.txt"]:
            zipf.write(f"{demo_dir}/{file_name}", arcname=f"{slug}/{file_name}")

    return {
        "title": meta["title"],
        "category": spec["category"],
        "price": meta.get("price", 29),
        "description": meta["description"],
        "tags": meta["tags"],
        "demoUrl": f"{demo_dir}/index.html",
        "buyUrl": "https://gumroad.com"
    }

def generate_daily_batch():
    if os.path.exists("templates.json"):
        try:
            with open("templates.json", "r", encoding="utf-8") as f:
                templates = json.load(f)
        except Exception:
            templates = []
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
            print(f"Successfully generated: {new_item['title']}")
            time.sleep(20)
        except Exception as e:
            print(f"Error generating template {index} ({spec['category']}): {e}")

def sync_gumroad_links():
    if not GUMROAD_ACCESS_TOKEN:
        print("Gumroad token missing. Skipping sync.")
        return

    if not os.path.exists("templates.json"):
        print("templates.json not found. Skipping sync.")
        return

    try:
        res = requests.get(
            "https://api.gumroad.com/v2/products",
            params={"access_token": GUMROAD_ACCESS_TOKEN},
            timeout=30
        )

        res.raise_for_status()
        result = res.json()

        if not result.get("success"):
            raise RuntimeError(f"Gumroad API error: {result}")

        products = result.get("products", [])

        with open("templates.json", "r", encoding="utf-8") as f:
            templates = json.load(f)

        updated = False

        for prod in products:
            if not prod.get("published"):
                continue

            for template in templates:
                if (
                    prod.get("name", "").strip().lower()
                    == template.get("title", "").strip().lower()
                ):
                    new_url = prod.get("short_url")

                    if new_url:
                        new_url += "?wanted=true"

                        if template.get("buyUrl") != new_url:
                            template["buyUrl"] = new_url
                            template["price"] = int(
                                prod.get("price", 2900) / 100
                            )
                            updated = True

        if updated:
            with open("templates.json", "w", encoding="utf-8") as f:
                json.dump(
                    templates, f, indent=2, ensure_ascii=False
                )

            print("Gumroad links synchronized successfully.")
        else:
            print("No Gumroad links needed updating.")

    except Exception as e:
        print(f"Gumroad sync failed: {e}")

if __name__ == "__main__":
    generate_daily_batch()
    sync_gumroad_links()