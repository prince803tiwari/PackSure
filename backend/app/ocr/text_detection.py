from app.schemas.ocr import DetectedTextItem


def sort_detections_reading_order(items: list[DetectedTextItem]) -> list[DetectedTextItem]:
    """Sort OCR bounding boxes top-to-bottom, then left-to-right."""
    def _sort_key(item: DetectedTextItem):
        if not item.bounding_box:
            return (0.0, 0.0)
        ys = [pt[1] for pt in item.bounding_box]
        xs = [pt[0] for pt in item.bounding_box]
        return (round(min(ys) / 15.0) * 15.0, min(xs))

    return sorted(items, key=_sort_key)


def filter_by_confidence(
    items: list[DetectedTextItem],
    min_confidence: float = 0.0,
) -> list[DetectedTextItem]:
    """Return detections whose confidence meets or exceeds min_confidence."""
    return [item for item in items if item.confidence >= min_confidence]


def average_confidence(items: list[DetectedTextItem]) -> float | None:
    if not items:
        return None
    return round(sum(item.confidence for item in items) / len(items), 4)
