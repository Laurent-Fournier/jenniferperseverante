import re
from html import escape
from urllib.parse import quote

from .models import ArticleLg


class Pattern:
    """
    Replace custom patterns in article content.

    Supported patterns:
        %%EMAIL%%
        %%PHONE%%
        %%FACEBOOK%%
        %%FACEBOOK-VIDEOS%%
        %%INSTAGRAM%%
        %%YOUTUBE%%
        %%STAR45%%
        %%STAR50%%

    Supported dynamic patterns:
        (Id:123)
        (Video:https://...)
    """

    STATIC_PATTERNS = {
        "%%EMAIL%%": "jennifer.perseverante@gmail.com",
        "%%FACEBOOK%%": "https://www.facebook.com/jenniferperseverante/",
        "%%FACEBOOK-VIDEOS%%": "https://www.facebook.com/jenniferperseverante/videos/",
        "%%INSTAGRAM%%": "https://www.instagram.com/jenniferperseverante/",
        "%%YOUTUBE%%": "https://www.youtube.com/channel/UCypPiuUYTPCPGUn5n_rXYcQ",
        "%%STAR45%%": '<img src="/static/images/stars45.png" style="display:inline" alt="4.5 stars">',
        "%%STAR50%%": '<img src="/static/images/stars50.png" style="display:inline" alt="5 stars">',
    }

    ID_PATTERN = re.compile(r"\(Id:(\d+)\)")
    VIDEO_PATTERN = re.compile(r"\(Video:([^)]+)\)")

    # -----------------------------------
    # Constructor
    # -----------------------------------
    def __init__(self, text: str, language_code: str):
        self.text = text or ""
        self.language_code = language_code

    def __str__(self) -> str:
        return "Pattern processing"

    def pre_process(self) -> str:
        """Replace (Id:123) by the corresponding article slug."""
        self.text = self._replace_article_ids(self.text)
        return self.text

    def post_process(self) -> str:
        """Replace static patterns and embed videos."""
        self.text = self._replace_static_patterns(self.text)
        self.text = self._replace_videos(self.text)
        self.text = self.replace_contact_link(self.text)
        return self.text

    # -----------------------------------
    # Article IDs
    # -----------------------------------

    def _replace_article_ids(self, text: str) -> str:
        """
        Replace all occurrences of (Id:123) with (article-slug)
        Unknown article IDs become (ERROR)
        """
        article_ids = set(self.ID_PATTERN.findall(text))

        if not article_ids:
            return text

        article_slugs = dict(
            ArticleLg.objects.filter(
                id__in=article_ids,
                language_code=self.language_code,
            ).values_list("id", "art_slug")
        )

        def replace(match: re.Match) -> str:
            article_id = int(match.group(1))
            slug = article_slugs.get(article_id) or "ERROR"
            return f"({slug})"

        return self.ID_PATTERN.sub(replace, text)

    # -----------------------------------
    # Static patterns
    # -----------------------------------
    def _replace_static_patterns(self, text: str) -> str:
        patterns = {
            **self.STATIC_PATTERNS,
            "%%PHONE%%": self._phone_html(),
        }

        for pattern, value in patterns.items():
            text = text.replace(pattern, value)

        return text

    def _phone_html(self) -> str:
        if self.language_code == "fr":
            return '<a href="tel:+33660648626">06 60 64 86 26</a>'

        return '<a href="tel:+33660648626">+33 6 60 64 86 26</a>'

    # -----------------------------------
    # Videos
    # -----------------------------------
    def _replace_videos(self, text: str) -> str:
        """Replace all (Video:URL) patterns."""

        return self.VIDEO_PATTERN.sub(self._video_replacement, text)

    def _video_replacement(self, match: re.Match) -> str:
        url = match.group(1).strip()

        if self._is_mp4(url):
            return self._render_mp4(url)

        if self._is_youtube(url):
            return self._render_youtube(url)

        if self._is_facebook(url):
            return self._render_facebook(url)

        # Unknown video provider:
        # Keep the original pattern instead of silently deleting it.
        return match.group(0)

    @staticmethod
    def _is_mp4(url: str) -> bool:
        return url.lower().split("?")[0].endswith(".mp4")

    @staticmethod
    def _is_youtube(url: str) -> bool:
        return url.startswith("https://www.youtube.com/embed/")

    @staticmethod
    def _is_facebook(url: str) -> bool:
        return url.startswith("https://www.facebook.com/")

    # -----------------------------------
    # Video rendering
    # -----------------------------------
    @staticmethod
    def _render_mp4(url: str) -> str:
        safe_url = escape(url, quote=True)

        return f"""
<video controls>
    <source src="{safe_url}" type="video/mp4">
    Your browser does not support the video tag.
</video>
""".strip()

    @staticmethod
    def _render_youtube(url: str) -> str:
        safe_url = escape(url, quote=True)

        return f"""
<div class="embed-responsive embed-responsive-16by9">
    <iframe
        src="{safe_url}"
        title="Jennifer Perseverante"
        referrerpolicy="strict-origin-when-cross-origin"
        allowfullscreen>
    </iframe>
</div>
""".strip()

    @staticmethod
    def _render_facebook(url: str) -> str:
        encoded_url = quote(url, safe="")

        facebook_url = (
            f"https://www.facebook.com/plugins/video.php?href={encoded_url}&show_text=0"
        )

        safe_url = escape(facebook_url, quote=True)

        return f"""
<div class="embed-responsive embed-responsive-16by9">
    <iframe
        src="{safe_url}"
        width="100%"
        style="
            border:none;
            overflow:hidden;
            width:100%;
            height:100%;
            position:absolute;
            top:0;
            left:0;
        "
        scrolling="no"
        frameborder="0"
        allowfullscreen="true"
        allow="autoplay; clipboard-write; encrypted-media;
               picture-in-picture; web-share">
    </iframe>
</div>
""".strip()

    # -----------------------------------
    # Click to Action
    # -----------------------------------
    def replace_contact_link(self, text: str) -> str:
        """Replace all Contact links."""
        urls = {"en": "contact-us", "fr": "contactez-nous", "es": "contactenos"}
        url = urls[self.language_code]
        pattern = rf'<a href="{re.escape(url)}">(.*?)</a>'

        replacement = f'<a class="cta" href="{url}">\\1</a>'

        return re.sub(pattern, replacement, text, flags=re.DOTALL)
