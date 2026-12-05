"""Public lookup contracts exercised without contacting providers."""
from unittest import TestCase
from unittest.mock import patch

from app.services.profiles import find_profiles


class ProfileSearchTests(TestCase):
    def test_spotify_name_retains_exact_result_and_other_indexed_candidates(self):
        url = "https://open.spotify.com/user/kyle"
        other = "https://open.spotify.com/user/someone-else"
        markup = f'<meta property="og:url" content="{url}"><meta property="og:title" content="Kyle">'
        def read(link, *, preview):
            if link != url:
                raise ValueError("unavailable")
            return markup, url

        def search(term, *, site, accept_url):
            self.assertEqual(term, "Kyle")
            self.assertTrue(accept_url(other))
            self.assertFalse(accept_url("https://open.spotify.com/artist/kyle"))
            return {"results": [{"title": "Kyle", "url": other, "text": "Indexed profile"}]}

        with patch("app.services.profiles.read_page", side_effect=read), patch("app.services.profiles.search_public", side_effect=search):
            results = find_profiles("spotify", "Kyle")["results"]
        self.assertEqual([(r["url"], r["source"]) for r in results], [(url, "profile"), (other, "index")])

    def test_gated_link_is_only_saved_as_a_link(self):
        with patch("app.services.profiles.read_page", side_effect=OSError), patch("app.services.profiles.search_public", side_effect=OSError):
            result, = find_profiles("linkedin", "https://www.linkedin.com/in/example/?trk=share")["results"]
            self.assertEqual(find_profiles("linkedin", "@missing")["results"], [])
        self.assertEqual(result["source"], "link")
        self.assertEqual(result["text"], "")
        self.assertEqual(result["url"], "https://www.linkedin.com/in/example")

    def test_wrong_provider_link_is_rejected_before_lookup(self):
        with patch("app.services.profiles.read_page") as read, self.assertRaises(ValueError):
            find_profiles("youtube", "https://example.com/@name")
        read.assert_not_called()
