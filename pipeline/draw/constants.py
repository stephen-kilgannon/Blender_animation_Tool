LAYER_STACK = (
    "back_hair",
    "body_base",
    "body_shadow",
    "garment_base",
    "garment_shadow",
    "garment_detail",
    "face_base",
    "face_features",
    "front_hair",
    "line",
    "fx",
)

WEIGHT_CLASSES = ("silhouette", "contour", "edge", "detail")

ROLES = frozenset({
    "skin", "skin.shadow", "skin.hi",
    "hair", "hair.shadow", "hair.hi",
    "suit", "suit.shadow", "shirt", "shirt.shadow", "trousers", "trousers.shadow",
    "accent", "glow", "line", "line.warm", "iris", "lip", "sclera",
})

LAYER_HINTS = ("body", "exposed", "garment", "face", "hair", "fx")

VIEWS = ("front", "side", "quarter")

EMOTIONS = ("Neutral", "Angry", "Stressed", "Happy", "Focused", "Defeated")

EMOTION_FRAME_MAP = {name: i + 1 for i, name in enumerate(EMOTIONS)}

MIN_POINTS = {
    "tube":   100,
    "panel":  100,
    "sleeve": 100,
    "band":    48,
    "patch":   40,
    "notch":   40,
    "seam":    24,
    "blob":    48,
}
