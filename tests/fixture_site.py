"""Keep checks of the author's site separate from fixed example paths."""

from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]


def authored_site(site):
    """Use a temporary copy of the actual website for content checks."""
    for name in ("content", "templates", "sass", "static"):
        shutil.copytree(ROOT / name, site / name)
    shutil.copy2(ROOT / "config.toml", site / "config.toml")


def sample_site(site, settings="navigation.toml"):
    """Use real templates, styles and scripts with independent sample pages."""
    for name in ("templates", "sass", "static"):
        shutil.copytree(ROOT / name, site / name)
    config = (ROOT / "tests/fixtures" / settings).read_text(encoding="utf-8")
    (site / "config.toml").write_text("compile_sass = true\n" + config, encoding="utf-8")
    content = site / "content"
    content.mkdir()
    for stem in ("about", "about.cn", "about.ja", "research", "teaching", "more"):
        (content / (stem + ".md")).write_text('+++\ntitle = "Sample"\n+++\nExample.\n')
