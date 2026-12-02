import random
import os
import json
import time
import zipfile
import requests
from datetime import datetime
from html.parser import HTMLParser

GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
GUMROAD_ACCESS_TOKEN = os.environ.get("GUMROAD_ACCESS_TOKEN")

TODAY_DATE = datetime.now().strftime("%Y-%m-%d")
DAILY_BATCH = [
    {
        "category": "saas",
        "type_instruction": """
        Create a premium commercial AI SaaS landing page.
        Include:
        - Stunning hero section
        - Professional navigation
        - Product dashboard mockup
        - Feature sections with icons
        - Pricing plans
        - Testimonials
        - FAQ section
        - Strong call to action
        - Professional footer

        Design: Premium dark Bento Grid,
        elegant typography, polished spacing,
        subtle animations and responsive layout.
        """
    },
    {
        "category": "portfolio",
        "type_instruction": """
        Create a premium creative developer portfolio.
        Include:
        - Unique hero section
        - Personal introduction
        - Featured projects gallery
        - Skills and services
        - Work experience
        - Client testimonials
        - Contact section
        - Professional footer

        Design: Minimalist editorial aesthetic,
        beautiful typography, refined animations,
        modern layouts and responsive design.
        """
    }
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

def clean_code_fences(text):
    text = text.strip()

    if text.startswith("```"):
        first_newline = text.find("\n")
        if first_newline != -1:
            text = text[first_newline + 1:]

    if text.endswith("```"):
        text = text[:-3]

    return text.strip()


class TemplateHTMLChecker(HTMLParser):

    def __init__(self):
        super().__init__()
        self.in_body = False
        self.tags = {}
        self.ids = set()
        self.internal_links = []
        self.has_viewport = False
        self.body_text = []

    def handle_starttag(self, tag, attrs):
        self.tags[tag] = self.tags.get(tag, 0) + 1

        if tag == "body":
            self.in_body = True

        attrs = dict(attrs)

        if attrs.get("id"):
            self.ids.add(attrs["id"])

        href = attrs.get("href", "")

        if href.startswith("#") and len(href) > 1:
            self.internal_links.append(href[1:])

        if (
            tag == "meta"
            and attrs.get("name", "").lower() == "viewport"
        ):
            self.has_viewport = True

    def handle_endtag(self, tag):
        if tag == "body":
            self.in_body = False

    def handle_data(self, data):
        if self.in_body:
            self.body_text.append(data)


def validate_html(html_code):

    errors = []

    if not html_code or len(html_code.strip()) < 800:
        errors.append("HTML content is too short")

    html = html_code.lower()

    if not html.lstrip().startswith("<!doctype html"):
        errors.append("Missing HTML5 DOCTYPE")

    checker = TemplateHTMLChecker()

    try:
        checker.feed(html_code)
        checker.close()
    except Exception as e:
        errors.append(f"HTML parsing error: {e}")
        return errors

    required_tags = [
        "html",
        "head",
        "body",
        "title",
        "style"
    ]

    for tag in required_tags:
        if checker.tags.get(tag, 0) == 0:
            errors.append(f"Missing required tag: <{tag}>")

    if not checker.has_viewport:
        errors.append("Missing responsive viewport meta tag")

    if "@media" not in html:
        errors.append("Missing responsive CSS media queries")

    # Check for placeholder content
    placeholders = [
        "lorem ipsum",
        "placeholder",
        "coming soon",
        "your brand",
        "your name",
        "replace this text"
    ]

    for phrase in placeholders:
        if phrase in html:
            errors.append(f"Placeholder content found: {phrase}")

    # Check internal navigation links
    for link in checker.internal_links:
        if link not in checker.ids:
            errors.append(f"Broken internal link: #{link}")

    # Check meaningful page content
    visible_text = " ".join(checker.body_text)

    if len(visible_text.strip()) < 150:
        errors.append("Insufficient visible page content")

    if errors:
        print("QUALITY CHECK: FAILED")

        for error in errors:
            print(f" - {error}")

    else:
        print("QUALITY CHECK: PASSED")

    return errors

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
        Build a premium, production-quality, responsive
        single-file HTML5 landing page.

        Title: {meta['title']}
        Concept: {meta['description']}
        Style Direction: {spec['type_instruction']}

        DESIGN REQUIREMENTS:
        - Stunning professional hero section.
        - Premium modern navigation.
        - Beautiful typography and spacing.
        - Professional feature cards.
        - High-quality visual hierarchy.
        - Modern animations and hover effects.
        - Responsive mobile-first layout.
        - Consistent colors and CSS variables.
        - Beautiful footer.
        - Realistic sample content.

        FUNCTIONAL REQUIREMENTS:
        - All navigation links must work.
        - Buttons must have meaningful actions.
        - Mobile navigation must work.
        - No broken links.
        - Semantic HTML5.
        - Accessible markup.
        - Embedded CSS inside the head.
        - No paid external dependencies.
        - No placeholder text or lorem ipsum.
        - No empty sections.

        QUALITY REQUIREMENTS:
        - Commercial-quality design.
        - Unique visual identity.
        - Clean and maintainable code.
        - Consistent spacing and alignment.
        - Desktop, tablet and mobile support.
        - Complete standalone HTML file.

        OUTPUT:
        Return ONLY complete HTML code.
        Start with <!DOCTYPE html>.
        Do not include Markdown code fences.
"""
    html_raw = ask_ai("You are a world-class frontend designer. Output ONLY raw HTML code.", code_prompt)
    html_code = clean_code_fences(html_raw)

    # STEP 3: Automatic quality inspection
    validation_errors = validate_html(html_code)

    if validation_errors:
        raise ValueError(
            "Template rejected by quality checker: "
            + "; ".join(validation_errors)
        )

    print("Template passed all quality checks!")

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
            time.sleep(30)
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