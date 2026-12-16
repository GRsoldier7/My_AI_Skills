"""A made-up website with planted faults, served on 127.0.0.1 only. Run it by hand: python3 -B tests/fake_site.py"""
import gzip
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

WORDS = "Plain words about garden tools, sharpening and repair in a small made-up town. " * 5
GOOD_LD = '<script type="application/ld+json; charset=utf-8">{"@graph": [{"@type": "Store"}]}</script>'

FAQ_LD = ('<script type="application/ld+json">{"@type": "FAQPage", "mainEntity": ['
          '{"@type": "Question", "name": "What\'s the price?", "acceptedAnswer": {"@type": "Answer", '
          '"text": "<p>It is $49 a month &amp; no more than that.</p>"}}, '
          '{"@type": "Question", "name": "Do you sharpen?", "acceptedAnswer": {"@type": "Answer", "text": "Yes."}}]}</script>')


def page(path, head="", body="", canonical="{root}{path}", title="Made-up garden tools", words=WORDS):
    link = '<link rel="canonical" href="%s">' % canonical if canonical else ""
    return ('<!doctype html><html lang="en"><head><title>%s</title><meta name="description" content="Made-up shop.">%s%s'
            "</head><body><h1>Tools</h1><p>%s</p>%s</body></html>" % (title, link, head, words, body)).replace("{path}", path)


PAGES = {
    "/": page("/", GOOD_LD, "<svg><title>icon</title></svg>"),
    "/good": page("/good"),
    "/hidden": page("/hidden", '<meta name="robots" content="noindex"><meta name="robots" content="max-snippet:20">'),
    "/hidden-google": page("/hidden-google", '<meta name="googlebot" content="none">'),
    "/hidden-header": page("/hidden-header"),
    "/off-site": page("/off-site", canonical="https://other.example/off-site"),
    "/dead-canonical": page("/dead-canonical", canonical="{root}/gone"),
    "/two-canonicals": page("/two-canonicals", '<link rel="canonical" href="/good">'),
    "/relative": page("/relative", canonical="relative"),
    "/broken-ld": page("/broken-ld", GOOD_LD + '<script type="application/ld+json">{"@type": "Product",}</script>'),
    "/faq-good": page("/faq-good", FAQ_LD, "<h2>What\u2019s the <em>price</em>?</h2><p>It is <b>$4</b>9 a month &amp; no more than that.</p>"
                      "<h3>Do you sharpen?</h3><p>Yes.</p>"),
    "/faq-bad": page("/faq-bad", FAQ_LD, "<h3>Do you sharpen?</h3><p>Yes.</p>"),
    "/price-in-script": page("/price-in-script", body='<div id="p"></div><script>show({"price":"\\u002449"})</script>'),
    "/price-in-text": page("/price-in-text", body="<p>From <b>$</b><b>49</b> a month</p>"),
    "/price-149": page("/price-149", body="<p>From $149, $490 or $49.50</p>"),
    "/empty-shell": page("/empty-shell", body="<script>draw()</script>", words=""),
    "/private/page": page("/private/page"),
    "/bar": page("/bar", title="One | two\nthree"),
    "/a&b": page("/a&b", canonical=None),
    "/caf%C3%A9": page("/caf%C3%A9"),
    "/latin": page("/latin", title="Caf\u00e9"),
}
REDIRECTS = {"/old": "/older", "/older": "/good", "/one-hop": "/good", "/loop-a": "/loop-b", "/loop-b": "/loop-a",
             "/to-file": "file:///etc/hostname", "/accent": "/caf\u00e9"}
ROBOTS = """\ufeffUser-agent: GPTBot
User-agent: PerplexityBot/1.0
Disallow: /

User-agent: *
Crawl-delay: 1
Disallow: /private
Sitemap: /sitemap.xml
"""


class Site(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port=0, **options):
        super().__init__(("127.0.0.1", port), Handler)
        self.root = "http://127.0.0.1:%d" % self.server_port
        self.methods, self.paths = set(), []
        self.soft_404, self.robots, self.home_header = True, (200, ROBOTS, "text/plain"), None
        self.listed = ["/", "/good", "/hidden", "/off-site", "/old", "/gone", "/a&amp;b"]
        self.sitemap, self.llms = None, (200, "<!doctype html><html><body>Not found</body></html>", "text/html")
        self.__dict__.update(options)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def answer(self, status, body=b"", kind="text/html; charset=utf-8", **more):
        body = body.replace("{root}", self.server.root).encode() if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", kind)
        for k, v in {"Content_Length": len(body), **more}.items():
            self.send_header(k.replace("_", "-"), str(v))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        site, path = self.server, self.path
        site.methods.add(self.command)
        site.paths.append(path)
        if path == "/robots.txt":
            return self.answer(*site.robots)
        if path == "/llms.txt":
            return self.answer(*site.llms)
        if path == "/sitemap.xml" and site.sitemap is not None:
            return self.answer(*site.sitemap)
        if path == "/sitemap.xml":
            return self.answer(200, "<sitemapindex><sitemap><loc>{root}/part.xml.gz</loc></sitemap></sitemapindex>", "text/xml")
        if path == "/part.xml.gz":
            locs = "".join("<url><loc><![CDATA[%s]]></loc></url>" % (site.root + p) if "amp" not in p
                           else "<url><loc> %s </loc></url>" % (site.root + p) for p in site.listed)
            xml = "<urlset><!-- <url><loc>%s/comment</loc></url> -->%s</urlset>" % (site.root, locs)
            return self.answer(200, gzip.compress(xml.encode()), "application/x-gzip")
        if path in REDIRECTS:
            to = REDIRECTS[path].encode().decode("latin-1")
            return self.answer(301, Location=to)
        if path == "/gone":
            return self.answer(404, "gone")
        if path == "/cut":
            return self.answer(200, "<html>short", Content_Length=5000)
        if path == "/drip":
            self.send_response(200)
            self.end_headers()
            try:
                for _ in range(100):
                    self.wfile.write(b"x")
                    self.wfile.flush()
                    time.sleep(0.05)
            except OSError:
                pass
            return None
        if path == "/latin":
            return self.answer(200, PAGES[path].replace("{root}", site.root).encode("latin-1"), "text/html; charset=iso-8859-1")
        if path == "/hidden-header":
            return self.answer(200, PAGES[path], X_Robots_Tag="otherbot: nofollow, googlebot: noindex")
        if path == "/" and site.home_header:
            return self.answer(200, PAGES[path], X_Robots_Tag=site.home_header)
        if path in PAGES:
            return self.answer(200, PAGES[path])
        return self.answer(200 if site.soft_404 else 404, page("/404", title="Not found", canonical=None))


if __name__ == "__main__":
    with Site(8765) as server:
        print("made-up site on %s (Ctrl+C stops it)" % server.root, flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
