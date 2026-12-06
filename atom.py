import re
import requests

START_URL = "https://url24.link/AtomSporTV"
FALLBACK_DOMAIN = "https://www.atomsportv480.top"
OUTPUT_FILE = "atom.m3u"

GREEN = "\033[92m"
RESET = "\033[0m"

HEADERS = {
    "Accept": "*/*",
    "Accept-Encoding": "gzip, deflate",
    "Accept-Language": "tr-TR,tr;q=0.8",
    "Connection": "keep-alive",
    "User-Agent": (
        "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/138.0.0.0 Mobile Safari/537.36"
    ),
    "Referer": "https://url24.link/",
}


def get_base_domain() -> str:
    """Ana domain'i yönlendirmeleri takip ederek bul."""
    try:
        r1 = requests.get(
            START_URL, headers=HEADERS, allow_redirects=False, timeout=10
        )
        loc1 = r1.headers.get("location")
        if not loc1:
            return FALLBACK_DOMAIN

        r2 = requests.get(
            loc1, headers=HEADERS, allow_redirects=False, timeout=10
        )
        loc2 = r2.headers.get("location")
        if loc2:
            base_domain = loc2.strip().rstrip("/")
            print(f"Ana Domain: {base_domain}")
            return base_domain

        return loc1.strip().rstrip("/")
    except Exception as e:
        print(f"Domain hatası: {e}")
        return FALLBACK_DOMAIN


def get_channel_m3u8(channel_id: str, base_domain: str) -> str | None:
    """Kanal ID'si üzerinden m3u8 linkini çıkar."""
    try:
        matches_url = f"{base_domain}/matches?id={channel_id}"
        res = requests.get(matches_url, headers=HEADERS, timeout=10)
        res.raise_for_status()
        html = res.text

        fetch_match = re.search(r"""fetch\(\s*['"]([^'"]+)['"]""", html)
        if not fetch_match:
            return None

        fetch_url = fetch_match.group(1).strip()
        if not fetch_url.startswith("http"):
            fetch_url = f"{base_domain}/{fetch_url.lstrip('/')}"
        if not fetch_url.endswith(channel_id):
            fetch_url = f"{fetch_url}{channel_id}"

        custom_headers = HEADERS.copy()
        custom_headers["Origin"] = base_domain
        custom_headers["Referer"] = f"{base_domain}/"

        res2 = requests.get(fetch_url, headers=custom_headers, timeout=10)
        res2.raise_for_status()
        fetch_data = res2.text

        m3u8_match = re.search(
            r'"(?:deismackanal|stream|url|source)"\s*:\s*"([^"]+\.m3u8[^"]*)"',
            fetch_data,
        )
        if m3u8_match:
            return m3u8_match.group(1).replace("\\/", "/").replace("\\", "")

        return None
    except Exception:
        return None


def get_all_possible_channels() -> list[dict]:
    """TV kanal ID listesini oluştur."""
    tv_channels = [
        ("bein-sports-1", "BEIN SPORTS 1"),
        ("bein-sports-2", "BEIN SPORTS 2"),
        ("bein-sports-3", "BEIN SPORTS 3"),
        ("bein-sports-4", "BEIN SPORTS 4"),
        ("s-sport", "S SPORT"),
        ("s-sport-2", "S SPORT 2"),
        ("tivibu-spor-1", "TİVİBU SPOR 1"),
        ("tivibu-spor-2", "TİVİBU SPOR 2"),
        ("tivibu-spor-3", "TİVİBU SPOR 3"),
        ("trt-spor", "TRT SPOR"),
        ("trt-yildiz", "TRT YILDIZ"),
        ("trt1", "TRT 1"),
        ("aspor", "ASPOR"),
    ]

    return [
        {"id": cid, "name": name, "group": "TV Kanalları"}
        for cid, name in tv_channels
    ]


def test_channels(channels: list[dict], base_domain: str) -> list[dict]:
    """Kanalları test et ve çalışanları döndür."""
    print(f"\n{len(channels)} kanal test ediliyor...")
    working = []

    for i, ch in enumerate(channels, start=1):
        print(f"{i:2d}. {ch['name']}...", end=" ", flush=True)
        m3u8_url = get_channel_m3u8(ch["id"], base_domain)
        if m3u8_url:
            print(f"{GREEN}✓{RESET}")
            working.append({**ch, "url": m3u8_url})
        else:
            print("✗")

    return working


def create_m3u(working_channels: list[dict], base_domain: str) -> None:
    """atom.m3u dosyasını yaz."""
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n")
        for ch in working_channels:
            f.write(
                f'#EXTINF:-1 tvg-id="{ch["id"]}" tvg-name="{ch["name"]}" '
                f'group-title="{ch["group"]}",{ch["name"]}\n'
            )
            f.write(f"#EXTVLCOPT:http-referrer={base_domain}/\n")
            f.write(f'#EXTVLCOPT:http-user-agent={HEADERS["User-Agent"]}\n')
            f.write(f'{ch["url"]}\n')

    print(f"\n{GREEN}[✓] {OUTPUT_FILE} oluşturuldu ({len(working_channels)} kanal).{RESET}")


def main() -> None:
    print(f"{GREEN}AtomSporTV M3U Oluşturucu{RESET}")
    print("=" * 60)

    base_domain = get_base_domain()
    channels = get_all_possible_channels()
    working = test_channels(channels, base_domain)

    if not working:
        print("\n❌ Hiç çalışan kanal bulunamadı; mevcut M3U korunuyor.")
        return

    create_m3u(working, base_domain)


if __name__ == "__main__":
    main()
