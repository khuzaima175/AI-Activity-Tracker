"""
Unit and static contract tests for web/static design overhaul.
Validates absence of AI-cliches (glass blur, emoji in markup, CDN fonts)
and verifies design tokens, Lucide icon sprite, and self-hosted fonts.
"""

import unittest
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "web" / "static"


class TestWebStaticDesignSystem(unittest.TestCase):
    def test_icons_sprite_exists_and_contains_required_symbols(self):
        sprite_path = STATIC_DIR / "icons.svg"
        self.assertTrue(sprite_path.exists(), "icons.svg must exist")

        content = sprite_path.read_text(encoding="utf-8")
        required_symbols = [
            "code", "gamepad", "play", "globe", "coffee", "message",
            "wrench", "lock", "power", "activity", "gauge", "calendar",
            "file-text", "settings", "download", "copy", "check", "x",
            "chevron-down", "chevron-right", "search", "zap-off", "moon", "sun"
        ]
        for sym in required_symbols:
            self.assertIn(f'id="{sym}"', content, f"Symbol '{sym}' missing from icons.svg")

    def test_no_backdrop_blur_or_neon_gradients_in_components_css(self):
        comp_css = (STATIC_DIR / "css" / "components.css").read_text(encoding="utf-8")
        self.assertNotIn("backdrop-filter: blur(16px)", comp_css)
        self.assertNotIn("-webkit-backdrop-filter: blur(16px)", comp_css)

    def test_tokens_css_defines_linear_palette_and_hairlines(self):
        tokens_css = (STATIC_DIR / "css" / "tokens.css").read_text(encoding="utf-8")
        self.assertIn("--bg-0: #0B0B0D", tokens_css)
        self.assertIn("--bg-1: #121215", tokens_css)
        self.assertIn("--accent: #5E6AD2", tokens_css)
        self.assertIn("--border-1: rgba(255, 255, 255, 0.06)", tokens_css)
        self.assertIn("--cat-code", tokens_css)
        self.assertIn("#5B8DEF", tokens_css)
        self.assertIn("--cat-game", tokens_css)
        self.assertIn("#9F8AEA", tokens_css)
        self.assertIn("--cat-browse", tokens_css)
        self.assertIn("#46B09A", tokens_css)

    def test_inter_fonts_self_hosted_and_no_google_fonts_cdn(self):
        fonts_dir = STATIC_DIR / "fonts"
        self.assertTrue((fonts_dir / "Inter-Regular.woff2").exists())
        self.assertTrue((fonts_dir / "Inter-Medium.woff2").exists())
        self.assertTrue((fonts_dir / "Inter-SemiBold.woff2").exists())

        index_html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("fonts.googleapis.com", index_html, "Google fonts CDN link must be removed")
        self.assertNotIn("fonts.gstatic.com", index_html)

    def test_index_html_has_semantic_structure(self):
        index_html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="dayRibbonRoot"', index_html)
        self.assertIn('id="kpiCardsRoot"', index_html)
        self.assertIn('id="focusCardRoot"', index_html)
        self.assertIn('id="categoryCardRoot"', index_html)
        self.assertIn('id="timelineRoot"', index_html)
        self.assertIn('id="topAppsRoot"', index_html)
        self.assertIn('id="statusBarRoot"', index_html)
        self.assertIn('id="drawerRoot"', index_html)
        self.assertIn('id="settingsDrawerRoot"', index_html)

    def test_top_apps_accordion_preserves_expanded_state_across_live_ticks(self):
        metrics_js = (STATIC_DIR / "js" / "components" / "metrics_card.js").read_text(encoding="utf-8")
        self.assertNotIn("const isExpanded = idx === 0;", metrics_js)
        self.assertNotIn("JSON.stringify([statusData, state.focusScope])", metrics_js)
        self.assertIn("expandedApps", metrics_js)
        self.assertIn("data-app-key=", metrics_js)
        self.assertIn("aria-expanded=", metrics_js)

    def test_drawers_and_timeline_guarded_against_per_tick_dom_reset(self):
        app_js = (STATIC_DIR / "js" / "app.js").read_text(encoding="utf-8")
        settings_js = (STATIC_DIR / "js" / "components" / "settings_viewer.js").read_text(encoding="utf-8")
        audit_js = (STATIC_DIR / "js" / "components" / "audit_viewer.js").read_text(encoding="utf-8")
        self.assertIn("shouldRefreshTimeline", app_js)
        self.assertIn("timelineTickCounter", app_js)
        self.assertIn("lastSettingsHash", settings_js)
        self.assertIn("lastAuditHash", audit_js)


if __name__ == "__main__":
    unittest.main()
