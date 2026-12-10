#!/usr/bin/env python3
"""HK Home Designer — Pure-Python architectural studio backend & server.

Requirements: Python 3.9+ standard library only.
Place `building-hero.png` in the same folder as this script and run:
    python hk_home_designer_py.py
"""

from __future__ import annotations

import csv
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import html
import json
from pathlib import Path
import threading
from typing import Any
from urllib.parse import parse_qs, quote, urlparse
import webbrowser

HERE = Path(__file__).resolve().parent
HERO_IMAGE = HERE / "building-hero.png"
INQUIRIES_CSV = HERE / "inquiries.csv"

STUDIO_CONFIG: dict[str, Any] = {
    "brand": "HK Home Designer",
    "tagline": "Your Vision, Our Design — Building Dreams, One Home at a Time.",
    "owner_role": "Freelance Architect & Home Designer",
    "location": "Pakistan, working with clients worldwide",
    "currency": "PKR",
    "whatsapp": "923255251561",
    "email": "hk2402250@gmail.com",
    "phone": "+92 325 5251561",
    "host": "127.0.0.1",
    "port": 8000,
    "social": {
        "Instagram": "https://instagram.com/",
        "Facebook": "https://facebook.com/",
        "LinkedIn": "https://linkedin.com/",
        "YouTube": "https://youtube.com/",
    },
}

SERVICES: list[dict[str, Any]] = [
    {
        "id": "2d-floor-plans",
        "icon": "▦",
        "name": "2D house floor plans",
        "tier": "standard",
        "starting_price": 10000,
        "summary": "Clear, dimensioned layouts planned around how your family lives.",
    },
    {
        "id": "3d-visualization",
        "icon": "◈",
        "name": "3D house design and visualization",
        "tier": "premium",
        "starting_price": 15000,
        "summary": "See your home in 3D before a single brick is laid.",
    },
    {
        "id": "modern-architecture",
        "icon": "⌂",
        "name": "Modern home architecture",
        "tier": "standard",
        "starting_price": 10000,
        "summary": "Clean lines, natural light and smart use of space.",
    },
    {
        "id": "luxury-villa",
        "icon": "♛",
        "name": "Luxury villa design",
        "tier": "premium",
        "starting_price": 15000,
        "summary": "Elegant, spacious villas with a premium finish.",
    },
    {
        "id": "interior-design",
        "icon": "✦",
        "name": "Interior design",
        "tier": "premium",
        "starting_price": 15000,
        "summary": "Layouts, finishes and details that make rooms feel right.",
    },
    {
        "id": "exterior-design",
        "icon": "▣",
        "name": "Exterior design",
        "tier": "standard",
        "starting_price": 10000,
        "summary": "Facades, entrances and outdoor spaces that stand out.",
    },
    {
        "id": "building-plans",
        "icon": "▤",
        "name": "Residential building plans",
        "tier": "standard",
        "starting_price": 10000,
        "summary": "Working plans prepared for construction.",
    },
    {
        "id": "custom-home",
        "icon": "✎",
        "name": "Custom home design",
        "tier": "premium",
        "starting_price": 15000,
        "summary": "A home shaped entirely by your requirements.",
    },
]

PORTFOLIO: list[dict[str, Any]] = [
    {
        "id": "proj-1",
        "title": "Modern family house",
        "category": "Houses",
        "description": "Photorealistic exterior visualization of a contemporary family home.",
        "image": "building-hero.png",
        "sample": True,
    },
    {
        "id": "proj-2",
        "title": "Luxury villa with pool",
        "category": "Villas",
        "description": "Sample concept with a columned entrance and pool.",
        "image": "",
        "sample": True,
    },
    {
        "id": "proj-3",
        "title": "3-bedroom floor plan",
        "category": "Floor plans",
        "description": "Sample 2D layout with labelled rooms.",
        "image": "",
        "sample": True,
    },
    {
        "id": "proj-4",
        "title": "3D massing study",
        "category": "3D models",
        "description": "Sample isometric view of a two-level home.",
        "image": "",
        "sample": True,
    },
    {
        "id": "proj-5",
        "title": "Split-level home",
        "category": "Houses",
        "description": "Sample concept with staggered volumes.",
        "image": "",
        "sample": True,
    },
    {
        "id": "proj-6",
        "title": "Garden villa",
        "category": "Villas",
        "description": "Sample concept with a wide, symmetrical front.",
        "image": "",
        "sample": True,
    },
    {
        "id": "proj-7",
        "title": "Compact family plan",
        "category": "Floor plans",
        "description": "Sample 2D layout for a smaller plot.",
        "image": "",
        "sample": True,
    },
    {
        "id": "proj-8",
        "title": "3D courtyard model",
        "category": "3D models",
        "description": "Sample isometric view of a single-level home.",
        "image": "",
        "sample": True,
    },
]

PROCESS_STEPS: list[dict[str, str]] = [
    {"title": "Discuss client requirements", "detail": "We talk through your needs, plot and budget."},
    {"title": "Create the concept", "detail": "I sketch layout and style ideas for your approval."},
    {"title": "Develop the floor plan", "detail": "The chosen concept becomes a detailed 2D plan."},
    {"title": "Prepare 3D designs", "detail": "You see your home from every angle."},
    {"title": "Deliver the final project", "detail": "You receive complete, organized files."},
]

REVIEWS: list[dict[str, str]] = [
    {"quote": "Sample placeholder review. Replace this with a genuine client testimonial.", "author": "Sample Client 1"},
    {"quote": "Sample placeholder review. Replace this with a genuine client testimonial.", "author": "Sample Client 2"},
    {"quote": "Sample placeholder review. Replace this with a genuine client testimonial.", "author": "Sample Client 3"},
]


def format_price(amount: int | None, tier: str) -> str:
    if amount is None:
        return "Contact for a quote"
    return f"From {STUDIO_CONFIG['currency']} {amount:,} ({tier})"


def filter_portfolio(category: str | None) -> list[dict[str, Any]]:
    if not category or category.strip().lower() in {"", "all"}:
        return PORTFOLIO
    target = category.strip().lower()
    return [item for item in PORTFOLIO if item["category"].lower() == target]


def build_whatsapp_url(message: str) -> str:
    return f"https://wa.me/{STUDIO_CONFIG['whatsapp']}?text={quote(message)}"


def build_mailto_url(subject: str, body: str) -> str:
    return f"mailto:{STUDIO_CONFIG['email']}?subject={quote(subject)}&body={quote(body)}"


def save_inquiry(payload: dict[str, str]) -> dict[str, Any]:
    required = ["name", "email", "message"]
    missing = [field for field in required if not payload.get(field, "").strip()]
    if missing:
        raise ValueError(f"Missing required fields: {', '.join(missing)}")

    record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "kind": payload.get("kind", "Project inquiry").strip() or "Project inquiry",
        "name": payload["name"].strip(),
        "email": payload["email"].strip(),
        "project_type": payload.get("project_type", "").strip(),
        "budget": payload.get("budget", "Not sure yet").strip() or "Not sure yet",
        "message": payload["message"].strip(),
    }

    is_new_file = not INQUIRIES_CSV.exists()
    with INQUIRIES_CSV.open("a", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(record.keys()))
        if is_new_file:
            writer.writeheader()
        writer.writerow(record)

    formatted_text = (
        f"{record['kind']} for {STUDIO_CONFIG['brand']}\n"
        f"Name: {record['name']}\n"
        f"Email: {record['email']}\n"
        f"Project type: {record['project_type'] or '-'}\n"
        f"Budget: {record['budget']}\n"
        f"Details: {record['message']}"
    )

    return {
        "saved_to": str(INQUIRIES_CSV.name),
        "record": record,
        "whatsapp_url": build_whatsapp_url(formatted_text),
        "mailto_url": build_mailto_url(record["kind"], formatted_text),
    }


def render_page(selected_category: str = "All", status_banner: str = "") -> str:
    esc = html.escape
    categories = ["All"] + list(dict.fromkeys(item["category"] for item in PORTFOLIO))
    filtered_items = filter_portfolio(selected_category)

    filter_links = " | ".join(
        f'<a href="/?category={quote(cat)}#portfolio"><strong>[{esc(cat)}]</strong></a>'
        if cat.lower() == selected_category.lower()
        else f'<a href="/?category={quote(cat)}#portfolio">{esc(cat)}</a>'
        for cat in categories
    )

    service_rows = "\n".join(
        f"<li><strong>{esc(s['icon'])} {esc(s['name'])}</strong> — "
        f"{esc(s['summary'])} <em>({esc(format_price(s['starting_price'], s['tier']))})</em></li>"
        for s in SERVICES
    )

    portfolio_cards = "\n".join(
        f"<li><strong>{esc(p['title'])}</strong> [{esc(p['category'])}] — "
        f"{esc(p['description'])}"
        f"{' <code>[building-hero.png]</code>' if p['image'] else ' <code>[Sample concept]</code>'}</li>"
        for p in filtered_items
    )

    process_items = "\n".join(
        f"<li><strong>{esc(step['title'])}:</strong> {esc(step['detail'])}</li>"
        for step in PROCESS_STEPS
    )

    review_items = "\n".join(
        f"<li>“{esc(r['quote'])}” — <strong>{esc(r['author'])}</strong></li>"
        for r in REVIEWS
    )

    banner_html = f"<p><strong>Status:</strong> {esc(status_banner)}</p>" if status_banner else ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(STUDIO_CONFIG['brand'])} — Python Backend</title>
</head>
<body>
<header>
  <h1>{esc(STUDIO_CONFIG['brand'])}</h1>
  <p>{esc(STUDIO_CONFIG['tagline'])}</p>
  <nav>
    <a href="#services">Services</a> |
    <a href="#portfolio">Portfolio</a> |
    <a href="#process">Process</a> |
    <a href="#hire">Hire Me</a> |
    <a href="#contact">Contact</a> |
    <a href="/api/services">JSON API</a>
  </nav>
</header>
<main>
  {banner_html}
  <section id="hero">
    <h2>Design Your Dream Home with Us</h2>
    <p>{esc(STUDIO_CONFIG['owner_role'])} • {esc(STUDIO_CONFIG['location'])}</p>
    <img src="/building-hero.png" alt="Modern home exterior" width="480">
  </section>

  <section id="services">
    <h2>Services</h2>
    <ul>{service_rows}</ul>
  </section>

  <section id="portfolio">
    <h2>Portfolio ({esc(selected_category)})</h2>
    <p>Filter by category: {filter_links}</p>
    <ul>{portfolio_cards}</ul>
  </section>

  <section id="process">
    <h2>Design Process</h2>
    <ol>{process_items}</ol>
  </section>

  <section id="hire">
    <h2>Hire Me / Submit Project Inquiry</h2>
    <form method="POST" action="/api/inquiries">
      <input type="hidden" name="kind" value="Project inquiry">
      <p><label>Name: <input type="text" name="name" required></label></p>
      <p><label>Email: <input type="email" name="email" required></label></p>
      <p><label>Project type:
        <select name="project_type">
          <option value="">Choose one</option>
          <option>2D floor plan</option>
          <option>3D house design and visualization</option>
          <option>Modern home architecture</option>
          <option>Luxury villa design</option>
          <option>Interior design</option>
          <option>Exterior design</option>
          <option>Residential building plans</option>
          <option>Custom home design</option>
        </select>
      </label></p>
      <p><label>Budget:
        <select name="budget">
          <option value="">Not sure yet</option>
          <option>Under 500,000 PKR</option>
          <option>500,000 to 2,000,000 PKR</option>
          <option>2,000,000 PKR and above</option>
          <option>Under USD 2,000</option>
          <option>USD 2,000 and above</option>
        </select>
      </label></p>
      <p><label>Requirements:<br><textarea name="message" rows="4" required></textarea></label></p>
      <button type="submit">Save Inquiry in Python</button>
    </form>
  </section>

  <section id="reviews">
    <h2>Client Reviews</h2>
    <ul>{review_items}</ul>
  </section>

  <section id="contact">
    <h2>Contact</h2>
    <p>Email: <a href="mailto:{esc(STUDIO_CONFIG['email'])}">{esc(STUDIO_CONFIG['email'])}</a></p>
    <p>Phone: <a href="tel:{esc(STUDIO_CONFIG['phone'])}">{esc(STUDIO_CONFIG['phone'])}</a></p>
    <p><a href="{esc(build_whatsapp_url('Hello HK Home Designer, I would like to discuss a home design project.'))}" target="_blank" rel="noopener">Chat on WhatsApp</a></p>
  </section>
</main>
</body>
</html>
"""


class StudioHandler(BaseHTTPRequestHandler):
    def _send_json(self, status_code: int, payload: Any) -> None:
        raw = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _send_html(self, status_code: int, body: str) -> None:
        raw = body.encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)

        if parsed.path == "/building-hero.png":
            if not HERO_IMAGE.exists():
                self.send_error(404, "building-hero.png not found")
                return
            data = HERO_IMAGE.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        if parsed.path == "/api/services":
            enriched = [
                {**svc, "price_label": format_price(svc["starting_price"], svc["tier"])}
                for svc in SERVICES
            ]
            self._send_json(200, {"currency": STUDIO_CONFIG["currency"], "services": enriched})
            return

        if parsed.path == "/api/portfolio":
            category = query.get("category", ["All"])[0]
            items = filter_portfolio(category)
            self._send_json(200, {"category": category, "count": len(items), "items": items})
            return

        if parsed.path == "/api/inquiries":
            if not INQUIRIES_CSV.exists():
                self._send_json(200, {"count": 0, "inquiries": []})
                return
            with INQUIRIES_CSV.open("r", encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
            self._send_json(200, {"count": len(rows), "inquiries": rows})
            return

        if parsed.path in {"/", "/index.html"}:
            category = query.get("category", ["All"])[0]
            self._send_html(200, render_page(selected_category=category))
            return

        self.send_error(404, "Route not found")

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path != "/api/inquiries":
            self.send_error(404, "Endpoint not found")
            return

        length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(length).decode("utf-8")
        content_type = self.headers.get("Content-Type", "")

        if "application/json" in content_type:
            data = json.loads(raw_body or "{}")
            normalized = {str(k).lower(): str(v) for k, v in data.items()}
        else:
            form_data = parse_qs(raw_body)
            normalized = {k.lower(): v[0] for k, v in form_data.items() if v}

        try:
            result = save_inquiry(normalized)
        except ValueError as exc:
            self._send_json(400, {"ok": False, "error": str(exc)})
            return

        if "application/json" in content_type:
            self._send_json(201, {"ok": True, **result})
        else:
            msg = (
                f"Inquiry saved to {result['saved_to']} for {result['record']['name']}. "
                f"WhatsApp link: {result['whatsapp_url']}"
            )
            self._send_html(201, render_page(status_banner=msg))

    def log_message(self, format: str, *args: Any) -> None:
        print(f"[{self.log_date_time_string()}] {format % args}")


def main() -> None:
    if not HERO_IMAGE.exists():
        raise SystemExit("Missing building-hero.png. Keep it beside hk_home_designer_py.py.")

    host = STUDIO_CONFIG["host"]
    port = int(STUDIO_CONFIG["port"])
    server = ThreadingHTTPServer((host, port), StudioHandler)
    url = f"http://{host}:{port}"

    print(f"{STUDIO_CONFIG['brand']} (Pure Python Server) running at {url}")
    print("API endpoints: /api/services | /api/portfolio?category=All | /api/inquiries")
    print("Press Ctrl+C to stop.")

    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()