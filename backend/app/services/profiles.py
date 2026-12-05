"""Find public profile pages and return only information the source publishes."""
import http.client
import re
from html.parser import HTMLParser
from urllib.parse import quote, unquote, urlsplit
from xml.etree import ElementTree

from .web import read_page, search_public


# Canonical host, profile path prefix, and alternate hosts used for shared links.
PROVIDERS = {
    "spotify": ("open.spotify.com", "/user/", ()),
    "youtube": ("www.youtube.com", "/@", ("youtube.com", "m.youtube.com")),
    "linkedin": ("www.linkedin.com", "/in/", ("linkedin.com",)),
    "instagram": ("www.instagram.com", "/", ("instagram.com",)),
    "reddit": ("www.reddit.com", "/user/", ("reddit.com",)),
    "x": ("x.com", "/", ("www.x.com", "twitter.com", "www.twitter.com")),
    "threads": ("www.threads.com", "/@", ("threads.com", "threads.net", "www.threads.net")),
    "facebook": ("www.facebook.com", "/", ("facebook.com",)),
    "tiktok": ("www.tiktok.com", "/@", ("tiktok.com",)),
    "discord": ("discord.com", "/users/", ()),
}
RESERVED = {"login", "signin", "accounts", "signup", "explore", "search", "home",
            "settings", "intent", "share", "help", "privacy", "about", "reels", "watch", "groups"}
READ_ERRORS = (ValueError, OSError, http.client.HTTPException)
FEED_ERRORS = READ_ERRORS + (ElementTree.ParseError,)


def profile_url(provider, link):
    host, prefix, aliases = PROVIDERS[provider]
    try:
        parts = urlsplit(link)
        if (parts.scheme not in {"http", "https"} or parts.hostname not in (host, *aliases)
                or parts.username or parts.password or parts.port is not None):
            return None
    except ValueError:
        return None
    path = unquote(parts.path).rstrip("/")
    if provider == "youtube" and re.fullmatch(r"/channel/UC[A-Za-z0-9_-]{22}", path):
        return f"https://{host}{path}"
    if not path.startswith(prefix):
        return None
    handle = path[len(prefix):]
    if not re.fullmatch(r"[\w.-]{1,110}", handle) or handle in {".", ".."}:
        return None
    if prefix == "/" and handle.lower() in RESERVED:
        return None
    if provider == "discord" and not re.fullmatch(r"[0-9]{15,22}", handle):
        return None
    return f"https://{host}{prefix}{quote(handle)}"


class PublicProfile(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta = {}
        self.playlists = {}
        self.playlist = None

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "meta" and fields.get("property") and fields.get("content"):
            self.meta.setdefault(fields["property"], fields["content"].strip())
        if tag == "a":
            match = re.fullmatch(r"/playlist/([A-Za-z0-9]{22})", fields.get("href") or "")
            self.playlist = match[1] if match else None

    def handle_data(self, data):
        if self.playlist and data.strip():
            self.playlists[self.playlist] = (self.playlists.get(self.playlist, "") + data)[:200]

    def handle_endtag(self, tag):
        if tag == "a":
            self.playlist = None


def public_profile(provider, url):
    raw, final = read_page(url, preview=True)
    if not profile_url(provider, final):
        return None
    page = PublicProfile()
    page.feed(raw)
    canonical = profile_url(provider, page.meta.get("og:url", ""))
    title = page.meta.get("og:title", "")
    if not canonical or not title:
        return None
    # YouTube publishes its stable channel ID as the canonical URL for a handle.
    if canonical != profile_url(provider, final) and not (
        provider == "youtube" and "/@" in final and "/channel/" in canonical
    ):
        return None
    items = []
    if provider == "spotify":
        items = [{"label": title.strip(), "url": f"https://open.spotify.com/playlist/{pid}"}
                 for pid, title in list(page.playlists.items())[:5]]
    elif provider == "youtube" and "/channel/" in canonical:
        channel_id = canonical.rsplit("/", 1)[1]
        try:
            xml, _ = read_page("https://www.youtube.com/feeds/videos.xml?channel_id=" + channel_id)
            atom = "{http://www.w3.org/2005/Atom}"
            for entry in ElementTree.fromstring(xml).findall(atom + "entry")[:5]:
                video_id = entry.findtext("{http://www.youtube.com/xml/schemas/2015}videoId", "")
                label = entry.findtext(atom + "title")
                if label and re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
                    items.append({"label": label[:200], "url": "https://www.youtube.com/watch?v=" + video_id})
        except FEED_ERRORS:
            pass  # The profile itself is still available when the uploads feed is empty or unavailable.
    return {"provider": provider, "title": title[:200], "url": url, "source": "profile",
            "text": page.meta.get("og:description", "")[:650], "items": items}


def find_profiles(provider, query):
    if not isinstance(provider, str) or provider not in PROVIDERS:
        raise ValueError("Choose a supported platform.")
    if not isinstance(query, str) or not 0 < len(query.strip()) <= 250:
        raise ValueError("Enter a name, handle, or public profile link (up to 250 characters).")
    query = query.strip()
    host, prefix, aliases = PROVIDERS[provider]
    if query.split("/", 1)[0].lower() in (host, *aliases):
        query = "https://" + query
    is_link = "://" in query
    name = query.removeprefix("@")
    direct = profile_url(provider, query if is_link else f"https://{host}{prefix}{quote(name, safe='')}")
    if is_link and not direct:
        raise ValueError("Paste a personal profile link from the selected platform.")
    if provider == "discord" and not direct:
        raise ValueError("Discord needs a profile link or numeric user ID for lookup.")
    paths = [direct] if direct else []
    if provider == "spotify" and direct and not is_link and name != name.lower():
        paths.append(f"https://{host}{prefix}{quote(name.lower())}")
    exact = is_link or query.startswith("@")
    results = {}
    for url in paths:
        try:
            candidate = public_profile(provider, url)
        except READ_ERRORS:
            candidate = None
        if candidate:
            results[url] = candidate
            if exact:
                return {"results": [candidate]}
            break
    term = unquote(direct.rsplit("/", 1)[1]).lstrip("@") if is_link else name
    def accept(url):
        canonical = profile_url(provider, url)
        return canonical and (not exact or canonical == direct)
    try:
        hits = search_public(term, site=host + prefix.rstrip("/@"), accept_url=accept)["results"]
    except FEED_ERRORS:
        hits = []
    for hit in hits:
        url = profile_url(provider, hit["url"])
        if url and url not in results:
            results[url] = {"provider": provider, "url": url, "source": "index",
                            "title": hit["title"], "text": hit["text"], "items": []}
    if is_link and not results:
        results[direct] = {"provider": provider, "url": direct, "source": "link",
                           "title": term, "text": "", "items": []}
    return {"results": list(results.values())}
