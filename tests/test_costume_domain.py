import pytest
from pipeline.costume.domain.base import CostumePiece


def test_costume_piece_is_abstract():
    with pytest.raises(TypeError):
        CostumePiece()


def test_costume_piece_requires_draw():
    class Concrete(CostumePiece):
        def draw(self, frame, geometry):
            pass
    piece = Concrete()
    assert hasattr(piece, "draw")
