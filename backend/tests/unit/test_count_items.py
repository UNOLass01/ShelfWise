import json, tempfile, os
from unittest.mock import MagicMock
from app.application.use_cases.count_items_in_frame import CountItemsInFrame
from app.infrastructure.ai.image_preprocessor import PreprocessResult

def make_pre():
    return PreprocessResult(
        image_bytes=b"fake", image_hash="abc123",
        original_size=(640,480), final_size=(640,480), was_resized=False
    )

def make_uc(label_map: dict) -> CountItemsInFrame:
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(label_map, f)
        path = f.name
    yolo = MagicMock()
    yolo.detect.return_value.count_by_label.return_value = {"bottle": 3, "box": 2}
    uc = CountItemsInFrame(yolo=yolo, label_map_path=path)
    os.unlink(path)
    return uc

def test_labels_mapped_to_skus():
    uc = make_uc({"bottle": "BOLT-M8", "box": "PIPE-50MM"})
    result = uc.execute(make_pre())
    assert result.counts == {"BOLT-M8": 3, "PIPE-50MM": 2}

def test_unknown_labels_ignored():
    uc = make_uc({"bottle": "UNKNOWN", "box": "PIPE-50MM"})
    result = uc.execute(make_pre())
    assert "UNKNOWN" not in result.counts
    assert result.counts.get("PIPE-50MM") == 2

def test_total_count():
    uc = make_uc({"bottle": "BOLT-M8", "box": "PIPE-50MM"})
    result = uc.execute(make_pre())
    assert result.total == 5