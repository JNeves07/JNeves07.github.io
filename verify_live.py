import re
import urllib.request

def get(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return r.status, r.read().decode("utf-8", "replace")

for url in ["https://jneves07.github.io/", "https://jneves07.github.io/SutuLab-V1/"]:
    try:
        status, body = get(url)
        print(url, status, len(body))
        if "SutuLab-V1/" in url:
            print("  assets:", re.findall(r"assets/index-[A-Za-z0-9_-]+\.(?:js|css)", body))
            print("  painel:", "Painel do instrutor" in body or "instructor" in body)
        else:
            for accent in ["cherry", "toxic", "aqua", "indigo"]:
                print(f"  {accent}:", body.count(f'data-accent="{accent}"'))
            print("  audience blocks:", body.count("project-audience"))
            print("  saas badges:", body.count("badge-saas"))
            print("  sutulab link:", "SutuLab-V1" in body)
            print("  sutu first accent index:", body.find('data-accent='))
            print("  order:", re.findall(r'data-accent="([a-z]+)"', body)[:6])
    except Exception as exc:
        print(url, "ERROR", exc)
