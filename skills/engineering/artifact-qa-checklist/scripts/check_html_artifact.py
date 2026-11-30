#!/usr/bin/env python3
"""HTML artifact QA checker."""

import argparse
import html.parser
import json
import pathlib
import re
import sys
import urllib.parse


class HTMLValidator(html.parser.HTMLParser):
    """Parse and validate HTML artifact."""

    def __init__(self):
        super().__init__()
        self.has_lang = False
        self.lang_value = None
        self.images = []
        self.headings = []
        self.external_urls = []
        self.has_print_media = False
        self.has_prefers_color_scheme = False
        self.style_content = ""
        self.in_style = False
        self.link_hrefs = []
        self.script_srcs = []
        self.iframe_srcs = []
        self.anchor_hrefs = []
        self.contrast_issues = []

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        
        if tag == "html":
            if "lang" in attrs_dict:
                self.lang_value = attrs_dict["lang"]
                self.has_lang = bool(self.lang_value and self.lang_value.strip())
        
        elif tag == "img":
            src = attrs_dict.get("src", "")
            alt = attrs_dict.get("alt")
            self.images.append({"src": src, "alt": alt})
        
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            level = int(tag[1])
            self.headings.append(level)
        
        elif tag == "link":
            href = attrs_dict.get("href", "")
            rel = attrs_dict.get("rel", "").lower()
            if href and "stylesheet" in rel:
                self.link_hrefs.append(href)
        
        elif tag == "script":
            src = attrs_dict.get("src", "")
            if src:
                self.script_srcs.append(src)
        
        elif tag == "iframe":
            src = attrs_dict.get("src", "")
            if src:
                self.iframe_srcs.append(src)
        
        elif tag == "a":
            href = attrs_dict.get("href", "")
            if href:
                self.anchor_hrefs.append(href)
        
        elif tag == "style":
            self.in_style = True

    def handle_endtag(self, tag):
        if tag == "style":
            self.in_style = False

    def handle_data(self, data):
        if self.in_style:
            self.style_content += data


def check_size(file_path, max_bytes):
    """Check 1: File size."""
    size = file_path.stat().st_size
    if size > max_bytes:
        return "FAIL", f"File size {size} exceeds {max_bytes} bytes"
    return "PASS", f"File size {size} bytes"


def is_external_url(url):
    """Check if URL is external (http/https) and not a data URI or fragment."""
    if url.startswith("data:"):
        return False
    if url.startswith("#"):
        return False
    if url.startswith("http://") or url.startswith("https://"):
        return True
    return False


def check_external_requests(validator):
    """Check 2: External requests."""
    external_found = []
    
    for src in validator.script_srcs:
        if is_external_url(src):
            external_found.append(("script src", src))
    
    for href in validator.link_hrefs:
        if is_external_url(href):
            external_found.append(("link stylesheet", href))
    
    for src in validator.iframe_srcs:
        if is_external_url(src):
            external_found.append(("iframe src", src))
    
    for src in [img["src"] for img in validator.images]:
        if is_external_url(src):
            external_found.append(("img src", src))
    
    # Check @import in CSS
    import_pattern = r'@import\s+(?:url\()?\s*["\']?(https?://[^\s"\')\;]+)'
    matches = re.finditer(import_pattern, validator.style_content)
    for match in matches:
        url = match.group(1)
        external_found.append(("@import", url))

    url_fn_pattern = r'url\(\s*[\'"]?(https?://[^\'")\s]+)'
    for match in re.finditer(url_fn_pattern, validator.style_content):
        url = match.group(1)
        external_found.append(("css url()", url))
    
    # Anchors are warnings, not failures
    anchor_warnings = []
    for href in validator.anchor_hrefs:
        if is_external_url(href):
            anchor_warnings.append(href)
    
    if external_found:
        urls = "; ".join(f"{t}: {u}" for t, u in external_found)
        return "FAIL", f"External URLs found: {urls}"
    
    if anchor_warnings:
        urls = "; ".join(anchor_warnings)
        return "WARN", f"External anchor links: {urls}"
    
    return "PASS", "No external resource requests"


def check_lang(validator):
    """Check 3: Language attribute."""
    if not validator.has_lang:
        return "FAIL", "<html> missing lang attribute or empty"
    return "PASS", f"lang='{validator.lang_value}'"


def check_alt(validator):
    """Check 4: Image alt attributes."""
    missing = [img["src"] for img in validator.images if img["alt"] is None]
    if missing:
        return "FAIL", f"Images missing alt: {'; '.join(missing)}"
    
    empty_alt = [img["src"] for img in validator.images if img["alt"] == ""]
    if empty_alt:
        return "PASS", f"Images with empty alt (decorative): {'; '.join(empty_alt)}"
    
    return "PASS", f"{len(validator.images)} images with alt"


def check_heading_order(validator):
    """Check 5: Heading order."""
    if not validator.headings:
        return "WARN", "No headings found"
    
    if validator.headings[0] != 1:
        return "WARN", "First heading is not h1"
    
    for i in range(len(validator.headings) - 1):
        current = validator.headings[i]
        next_h = validator.headings[i + 1]
        if next_h > current + 1:
            return "FAIL", f"Heading levels skip from h{current} to h{next_h}"
    
    return "PASS", f"Heading order valid: {validator.headings}"


def check_contrast_hints(validator):
    """Check 6: Contrast hints (color without background or vice versa)."""
    # Simple regex-based check for style rules with color or background-color
    # Rules are split by { }
    rules = re.split(r'\{|\}', validator.style_content)
    issues = []
    
    for i in range(0, len(rules) - 1, 2):
        rule_body = rules[i + 1] if i + 1 < len(rules) else ""
        has_color = bool(re.search(r'color\s*:', rule_body))
        has_bg_color = bool(re.search(r'background-color\s*:', rule_body))
        
        if (has_color and not has_bg_color) or (has_bg_color and not has_color):
            issues.append(f"Rule has {'color' if has_color else 'background-color'} but not both")
    
    if issues:
        return "WARN", f"Contrast hint: {issues[0]}"
    
    return "PASS", "Color and background-color balanced in style rules"


def check_print_css(validator):
    """Check 7: Print media CSS."""
    if "@media print" in validator.style_content or "@media(print" in validator.style_content:
        return "PASS", "@media print found"
    return "FAIL", "No @media print in style tags"


def check_dark_mode(validator):
    """Check 8: Dark mode support."""
    if "prefers-color-scheme" in validator.style_content:
        return "PASS", "prefers-color-scheme found"
    return "FAIL", "No prefers-color-scheme in style tags"


def main():
    parser = argparse.ArgumentParser(description="HTML artifact QA checker")
    parser.add_argument("file", type=pathlib.Path, help="HTML file to check")
    parser.add_argument("--json", action="store_true", help="Output JSON format")
    parser.add_argument("--max-bytes", type=int, default=1_000_000, help="Max file size")
    
    args = parser.parse_args()
    
    if not args.file.exists():
        print(f"Error: File not found: {args.file}", file=sys.stderr)
        return 2
    
    try:
        content = args.file.read_text(encoding="utf-8")
    except Exception as e:
        print(f"Error reading file: {e}", file=sys.stderr)
        return 2
    
    validator = HTMLValidator()
    try:
        validator.feed(content)
    except Exception as e:
        print(f"Error parsing HTML: {e}", file=sys.stderr)
        return 2
    
    checks = [
        ("size", check_size(args.file, args.max_bytes)),
        ("external_requests", check_external_requests(validator)),
        ("lang", check_lang(validator)),
        ("alt", check_alt(validator)),
        ("heading_order", check_heading_order(validator)),
        ("contrast_hints", check_contrast_hints(validator)),
        ("print_css", check_print_css(validator)),
        ("dark_mode", check_dark_mode(validator)),
    ]
    
    has_fail = any(status == "FAIL" for _, (status, _) in checks)
    
    if args.json:
        output = {
            "checks": [
                {"name": name, "status": status, "message": message}
                for name, (status, message) in checks
            ],
            "exit_code": 1 if has_fail else 0
        }
        print(json.dumps(output, indent=2))
    else:
        for name, (status, message) in checks:
            print(f"{status}: {name} - {message}")
    
    return 1 if has_fail else 0


if __name__ == "__main__":
    sys.exit(main())
