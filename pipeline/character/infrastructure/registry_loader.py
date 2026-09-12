class Registry:
    def resolve_anatomy(self, char_cfg: dict) -> dict:
        return dict(char_cfg.get("anatomy", {}))

    def resolve_pose(self, char_cfg: dict) -> dict:
        return dict(char_cfg.get("pose", {}))
