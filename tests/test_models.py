import pytest

torch = pytest.importorskip("torch")

from vpi.models import speed_up_patch_embedding  # noqa: E402


def test_faster_patch_embedding_gives_the_same_values():
    model = torch.nn.Sequential(torch.nn.Conv3d(3, 8, (2, 16, 16), stride=(2, 16, 16)))
    patches = torch.randn(5, 3, 2, 16, 16)
    before = model(patches)
    assert speed_up_patch_embedding(model) == 1
    after = model(patches)
    assert after.shape == before.shape
    assert torch.allclose(after, before, atol=1e-5)
    larger = torch.randn(1, 3, 4, 32, 32)  # several patches at once: still a real convolution
    assert model(larger).shape == (1, 8, 2, 2, 2)
