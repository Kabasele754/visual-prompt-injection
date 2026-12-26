import numpy as np
import pytest
from PIL import Image

from vpi.photos import prepare_photos


@pytest.fixture
def data_dir(tmp_path):
    """Six textured photos, split into two pilot and three test photos."""
    raw = tmp_path / "data" / "raw"
    raw.mkdir(parents=True)
    rng = np.random.default_rng(0)
    for i in range(6):
        small = Image.fromarray(rng.integers(40, 200, (12, 16, 3), dtype=np.uint8))
        small.resize((1600, 1200)).save(raw / f"p{i}.jpg")
    prepare_photos(tmp_path / "data", n_pilot=2, n_test=3)
    return tmp_path / "data"
