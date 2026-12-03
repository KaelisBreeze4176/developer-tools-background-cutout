import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from background_cutout_service import decide_listing


def test_png_cutout_is_publishable_for_a_listing():
    decision = decide_listing("terminal-card.jpg", "png")

    assert decision.publishable is True
    assert decision.filename == "terminal-card.jpg"
    assert decision.reason == "transparent cutout is ready for the listing"

