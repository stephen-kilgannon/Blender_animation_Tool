import json
import os

_DEFAULT_REGISTRY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "registry")


class Registry:
    def __init__(self, registry_dir: str = _DEFAULT_REGISTRY):
        self._dir = registry_dir
        self.base_anatomy    = self._load("base_anatomy.json")
        self.materials       = self._load("materials.json")
        self.hair_styles     = self._load("hair_styles.json")
        self.pose_library    = self._load("pose_library.json")
        self.accessory_types = self._load("accessory_types.json")
        self.fx_types        = self._load("fx_types.json")

    def _load(self, filename: str):
        with open(os.path.join(self._dir, filename)) as f:
            return json.load(f)

    def resolve_anatomy(self, char_cfg: dict) -> dict:
        params = self.base_anatomy["base"].copy()

        anat_cfg  = char_cfg.get("anatomy", {})
        gen_cfg   = char_cfg.get("gen", {})
        face_cfg  = char_cfg.get("face", {})

        build  = anat_cfg.get("build")  or gen_cfg.get("build",  "athletic")
        gender = anat_cfg.get("gender") or gen_cfg.get("gender", "neutral")
        face_preset = face_cfg.get("preset") or gen_cfg.get("face_shape", "")

        params.update(self.base_anatomy["build_presets"].get(build, {}))
        params.update(self.base_anatomy["gender_presets"].get(gender, {}))
        params.update(self.base_anatomy["face_presets"].get(face_preset, {}))

        overridable = {k: v for k, v in anat_cfg.items() if k not in ("build", "gender")}
        params.update(overridable)

        face_fields = {"eye_rx", "eye_rz", "brow_weight", "jaw_taper", "face_width"}
        for k in face_fields:
            if k in face_cfg:
                params[k] = face_cfg[k]

        if "head_count" in gen_cfg and "head_count" not in anat_cfg:
            params["head_count"] = gen_cfg["head_count"]

        return params

    def resolve_pose(self, char_cfg: dict) -> dict:
        pose_cfg = char_cfg.get("pose", {})
        preset   = pose_cfg.get("preset", "neutral_a")
        pose     = self.pose_library.get(preset, self.pose_library["neutral_a"]).copy()
        for k, v in pose_cfg.items():
            if k != "preset":
                pose[k] = v
        return pose
