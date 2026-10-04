import pytest

from pipeline.draw.compositor import material_name, sort_key
from pipeline.draw.types import Path, Vec3


def _path(role="suit", weight="contour", hint="garment", depth=0.0, closed=True):
    return Path(points=(Vec3(0, 0, 0), Vec3(1, 0, 0), Vec3(1, 0, 1)),
                closed=closed, role=role, weight=weight,
                layer_hint=hint, depth=depth)


def test_material_name_is_title_cased_with_a_gp_prefix():
    assert material_name("skin") == "GP.Skin"
    assert material_name("suit") == "GP.Suit"


def test_material_name_keeps_dotted_qualifiers():
    assert material_name("skin.shadow") == "GP.Skin.Shadow"
    assert material_name("hair.hi") == "GP.Hair.Hi"


def test_material_name_handles_the_warm_line_role():
    assert material_name("line.warm") == "GP.Line.Warm"


def test_material_name_is_deterministic():
    assert material_name("suit.shadow") == material_name("suit.shadow")


def test_material_name_rejects_an_unknown_role():
    with pytest.raises(KeyError):
        material_name("leather")


def test_sort_key_orders_by_the_layer_stack_first():
    body = _path(hint="body", weight="contour", depth=-5.0)
    garment = _path(hint="garment", weight="contour", depth=5.0)
    assert sort_key(body) < sort_key(garment)


def test_sort_key_puts_farther_paths_first_within_a_layer():
    near = _path(depth=-1.0)
    far = _path(depth=3.0)
    assert sort_key(far) < sort_key(near)


def test_sort_key_draws_an_outer_piece_over_an_inner_one_whatever_their_depth():
    # The shirt panel's joints sit nearer than the blazer's once posture moves
    # the chest forward; the blazer must still cover it.
    from dataclasses import replace
    shirt = replace(_path(depth=-0.05), order=1)
    blazer = replace(_path(depth=0.0), order=4)
    assert sort_key(shirt) < sort_key(blazer)


def test_a_limb_clearly_in_front_draws_over_an_outer_piece_behind_it():
    # In profile a shirt sleeve hangs in front of a vest's side: an outer piece
    # sits a fabric's thickness further out, not in front of everything.
    from dataclasses import replace
    sleeve = replace(_path(depth=-0.58), order=1)
    vest = replace(_path(depth=-0.28), order=4)
    assert sort_key(vest) < sort_key(sleeve)


def test_a_path_defaults_to_order_zero():
    assert _path().order == 0


def test_sort_key_ties_depths_that_differ_only_by_float_noise():
    fill = _path(role="skin", hint="exposed", depth=-0.556280904759457)
    seam = _path(role="skin", hint="exposed", depth=-0.5562809047594569, closed=False)
    assert sort_key(fill) == sort_key(seam)


def test_sort_key_is_a_tuple_of_comparable_scalars():
    key = sort_key(_path())
    assert isinstance(key, tuple)
    assert all(isinstance(k, (int, float)) for k in key)


def test_sorting_a_mixed_list_groups_by_layer():
    from pipeline.draw.constants import LAYER_STACK
    from pipeline.draw.compositor import layer_for
    paths = [
        _path(hint="fx", role="glow", weight="detail"),
        _path(hint="body", role="skin", weight="silhouette"),
        _path(hint="garment", role="suit", weight="contour"),
    ]
    ordered = sorted(paths, key=sort_key)
    indices = [LAYER_STACK.index(layer_for(p.layer_hint, p.weight, p.role))
               for p in ordered]
    assert indices == sorted(indices)


class TestWeights:
    STYLE = {
        "base_radius_frac": 0.0035,
        "weights": {"silhouette": 1.00, "contour": 0.62, "edge": 0.40, "detail": 0.24},
        "shadow_shift": -0.34,
        "highlight_shift": 0.22,
    }

    def test_base_radius_is_a_fraction_of_figure_height(self):
        from pipeline.draw.compositor import base_radius
        assert base_radius(self.STYLE, 6.0) == pytest.approx(0.021)

    def test_base_radius_scales_with_height(self):
        from pipeline.draw.compositor import base_radius
        assert base_radius(self.STYLE, 7.5) > base_radius(self.STYLE, 6.0)

    def test_the_four_classes_come_out_in_descending_order(self):
        from pipeline.draw.compositor import line_width_for
        got = [line_width_for(w, self.STYLE, 6.0)
               for w in ("silhouette", "contour", "edge", "detail")]
        assert got == sorted(got, reverse=True), got
        assert len(set(got)) == 4, got

    def test_silhouette_width_matches_the_derivation(self):
        from pipeline.draw.compositor import line_width_for
        assert line_width_for("silhouette", self.STYLE, 6.0) == 21

    def test_contour_edge_and_detail_match_the_derivation(self):
        from pipeline.draw.compositor import line_width_for
        assert line_width_for("contour", self.STYLE, 6.0) == 13
        assert line_width_for("edge", self.STYLE, 6.0) == 8
        assert line_width_for("detail", self.STYLE, 6.0) == 5

    def test_ratios_hold_when_height_changes(self):
        from pipeline.draw.compositor import line_width_for
        a = line_width_for("silhouette", self.STYLE, 6.0)
        b = line_width_for("contour", self.STYLE, 6.0)
        a2 = line_width_for("silhouette", self.STYLE, 9.0)
        b2 = line_width_for("contour", self.STYLE, 9.0)
        assert (b / a) == pytest.approx(b2 / a2, rel=0.08)

    def test_width_is_never_below_one(self):
        from pipeline.draw.compositor import line_width_for
        tiny = {**self.STYLE, "base_radius_frac": 0.00001}
        assert line_width_for("detail", tiny, 1.0) >= 1

    def test_unknown_weight_class_raises_and_names_the_valid_ones(self):
        from pipeline.draw.compositor import line_width_for
        with pytest.raises(KeyError) as exc:
            line_width_for("hairline", self.STYLE, 6.0)
        assert "hairline" in str(exc.value) and "silhouette" in str(exc.value)

    def test_a_style_block_missing_a_weight_raises(self):
        from pipeline.draw.compositor import line_width_for
        broken = {**self.STYLE, "weights": {"silhouette": 1.0}}
        with pytest.raises(KeyError):
            line_width_for("contour", broken, 6.0)

    def test_closed_paths_never_taper(self):
        from pipeline.draw.compositor import taper_for
        for weight in ("silhouette", "contour", "edge", "detail"):
            assert taper_for(weight, closed=True) == 0.0, weight

    def test_open_silhouette_and_contour_do_not_taper(self):
        from pipeline.draw.compositor import taper_for
        assert taper_for("silhouette", closed=False) == 0.0
        assert taper_for("contour", closed=False) == 0.0

    def test_edge_tapers_lightly_and_detail_tapers_more(self):
        from pipeline.draw.compositor import taper_for
        edge = taper_for("edge", closed=False)
        detail = taper_for("detail", closed=False)
        assert 0.0 < edge < detail <= 1.0

    def test_taper_matches_the_published_table(self):
        from pipeline.draw.compositor import TAPER_BY_WEIGHT
        assert TAPER_BY_WEIGHT == {
            "silhouette": 0.0, "contour": 0.0, "edge": 0.15, "detail": 0.35,
        }


class TestLayers:
    def test_every_output_is_in_the_layer_stack(self):
        from pipeline.draw.constants import LAYER_HINTS, LAYER_STACK, ROLES, WEIGHT_CLASSES
        from pipeline.draw.compositor import layer_for
        for hint in LAYER_HINTS:
            for weight in WEIGHT_CLASSES:
                for role in sorted(ROLES):
                    assert layer_for(hint, weight, role) in LAYER_STACK

    def test_no_layer_is_named_after_a_body_part(self):
        from pipeline.draw.constants import LAYER_STACK
        forbidden = {"torso", "head", "neck", "arm_l", "arm_r", "hand_l",
                     "hand_r", "leg_l", "leg_r", "shoe_l", "shoe_r", "color",
                     "shadow", "hair", "face"}
        assert not (set(LAYER_STACK) & forbidden)

    def test_garments_never_land_in_a_body_layer(self):
        from pipeline.draw.compositor import layer_for
        for weight in ("silhouette", "contour", "edge", "detail"):
            for role in ("suit", "shirt", "suit.shadow", "accent"):
                got = layer_for("garment", weight, role)
                assert got.startswith("garment"), (weight, role, got)

    def test_body_strokes_land_in_a_body_layer(self):
        from pipeline.draw.compositor import layer_for
        assert layer_for("body", "silhouette", "skin") == "body_base"
        assert layer_for("body", "contour", "skin") == "body_base"

    def test_shadow_roles_route_to_the_matching_shadow_layer(self):
        from pipeline.draw.compositor import layer_for
        assert layer_for("body", "contour", "skin.shadow") == "body_shadow"
        assert layer_for("garment", "contour", "suit.shadow") == "garment_shadow"

    def test_garment_detail_gets_its_own_layer(self):
        from pipeline.draw.compositor import layer_for
        assert layer_for("garment", "detail", "suit") == "garment_detail"

    def test_face_silhouette_and_features_are_separated(self):
        from pipeline.draw.compositor import layer_for
        assert layer_for("face", "silhouette", "skin") == "face_base"
        assert layer_for("face", "detail", "line") == "face_features"

    def test_fx_always_goes_to_fx(self):
        from pipeline.draw.compositor import layer_for
        assert layer_for("fx", "detail", "glow") == "fx"
        assert layer_for("fx", "silhouette", "accent") == "fx"

    def test_line_roles_go_to_the_line_layer(self):
        from pipeline.draw.compositor import layer_for
        assert layer_for("body", "silhouette", "line") == "line"
        assert layer_for("garment", "contour", "line.warm") == "line"

    def test_exposed_skin_composites_in_the_garment_stack(self):
        from pipeline.draw.compositor import layer_for
        assert layer_for("exposed", "contour", "skin") == "garment_base"
        assert layer_for("exposed", "edge", "skin") == "garment_base"
        assert layer_for("exposed", "detail", "skin") == "garment_base"

    def test_every_exposed_stroke_shares_its_fills_layer_whatever_role_or_weight(self):
        from pipeline.draw.compositor import layer_for
        from pipeline.draw.constants import ROLES, WEIGHT_CLASSES
        for weight in WEIGHT_CLASSES:
            for role in sorted(ROLES):
                assert layer_for("exposed", weight, role) == "garment_base", (weight, role)

    def test_exposed_skin_draws_over_a_garment_only_when_nearer(self):
        from dataclasses import replace
        blazer = replace(_path(depth=0.0), order=4)
        near = _path(role="skin", hint="exposed", depth=-0.8)
        far = _path(role="skin", hint="exposed", depth=0.8)
        level = _path(role="skin", hint="exposed", depth=0.0)
        assert sort_key(near) > sort_key(blazer)
        assert sort_key(far) < sort_key(blazer)
        assert sort_key(level) < sort_key(blazer)

    def test_an_unknown_layer_hint_raises_and_names_the_valid_ones(self):
        from pipeline.draw.compositor import layer_for
        with pytest.raises(KeyError) as exc:
            layer_for("prop", "contour", "suit")
        assert "prop" in str(exc.value) and "garment" in str(exc.value)


class TestComposite:
    STYLE = TestWeights.STYLE

    def _palette(self):
        from pipeline.draw.palette import build_palette
        return build_palette({
            "skin": "#B89870", "hair": "#3D2B1A", "suit": "#2A3447",
            "shirt": "#B8D0E4", "accent": "#00FFFF", "glow": "#00FFFF",
            "line": "#1A1410", "line.warm": "#4A3528",
            "iris": "#6E8E7A", "lip": "#7A5548",
        }, self.STYLE)

    def _paths(self):
        return [
            _path(role="glow", weight="detail", hint="fx", depth=-1.0, closed=False),
            _path(role="skin", weight="silhouette", hint="body", depth=0.0),
            _path(role="suit", weight="contour", hint="garment", depth=-0.2),
            _path(role="suit", weight="detail", hint="garment", depth=-0.3,
                  closed=False),
            _path(role="skin.shadow", weight="contour", hint="body", depth=0.1),
        ]

    def test_it_returns_one_strokespec_per_path(self):
        from pipeline.draw.compositor import composite
        got = composite(self._paths(), "front", self.STYLE, self._palette(), 6.0)
        assert len(got) == len(self._paths())

    def test_output_is_strokespec_instances(self):
        from pipeline.draw.compositor import composite
        from pipeline.gp.domain.stroke_spec import StrokeSpec
        got = composite(self._paths(), "front", self.STYLE, self._palette(), 6.0)
        assert all(isinstance(s, StrokeSpec) for s in got)

    def test_points_are_projected_three_tuples(self):
        from pipeline.draw.compositor import composite
        got = composite(self._paths(), "front", self.STYLE, self._palette(), 6.0)
        for spec in got:
            assert spec.points
            assert all(len(p) == 3 for p in spec.points)

    def test_projected_height_lands_in_z_and_y_is_flat(self):
        from pipeline.draw.compositor import composite
        path = Path(points=(Vec3(0.2, 0.3, 4.5), Vec3(0.4, 0.1, 5.0)),
                    closed=False, role="suit", weight="contour",
                    layer_hint="garment", depth=0.0)
        got = composite([path], "front", self.STYLE, self._palette(), 6.0)
        assert [p[1] for p in got[0].points] == [0.0, 0.0]
        assert [p[2] for p in got[0].points] == [4.5, 5.0]

    @pytest.mark.parametrize("view", ["front", "side", "quarter"])
    def test_each_view_is_drawn_in_the_plane_its_camera_faces(self, view):
        # The sprite cameras orbit the figure (front at -Y, side at +X, quarter
        # between), as the legacy per-view frames assume; a stroke left in the
        # front plane is seen edge-on by the side camera.
        from pipeline.draw.compositor import composite
        from pipeline.draw.projection import project, screen_right
        v3 = Vec3(0.2, 0.3, 4.5)
        path = Path(points=(v3, Vec3(0.4, 0.1, 5.0)), closed=False, role="suit",
                    weight="contour", layer_hint="garment", depth=0.0)
        got = composite([path], view, self.STYLE, self._palette(), 6.0)[0].points[0]
        u, v, _ = project(v3, view)
        r = screen_right(view)
        assert got == pytest.approx((u * r.x, u * r.y, v))

    def test_material_is_a_gp_name_not_a_role(self):
        from pipeline.draw.compositor import composite
        got = composite(self._paths(), "front", self.STYLE, self._palette(), 6.0)
        assert all(s.material.startswith("GP.") for s in got)

    def test_every_layer_is_in_the_stack(self):
        from pipeline.draw.constants import LAYER_STACK
        from pipeline.draw.compositor import composite
        got = composite(self._paths(), "front", self.STYLE, self._palette(), 6.0)
        assert all(s.layer in LAYER_STACK for s in got)

    def test_no_stroke_lands_in_a_layer_called_color_or_torso(self):
        from pipeline.draw.compositor import composite
        got = composite(self._paths(), "front", self.STYLE, self._palette(), 6.0)
        assert not {s.layer for s in got} & {"color", "torso"}

    def test_line_widths_come_from_the_weight_classes(self):
        from pipeline.draw.compositor import composite, line_width_for
        got = composite(self._paths(), "front", self.STYLE, self._palette(), 6.0)
        allowed = {line_width_for(w, self.STYLE, 6.0)
                   for w in ("silhouette", "contour", "edge", "detail")}
        assert {s.line_width for s in got} <= allowed

    def test_no_cyclic_stroke_carries_a_taper(self):
        from pipeline.draw.compositor import composite
        got = composite(self._paths(), "front", self.STYLE, self._palette(), 6.0)
        assert all(s.taper == 0.0 for s in got if s.cyclic)

    def test_cyclic_mirrors_the_path_closed_flag(self):
        from pipeline.draw.compositor import composite
        paths = self._paths()
        got = composite(paths, "front", self.STYLE, self._palette(), 6.0)
        assert [s.cyclic for s in got] == [
            p.closed for p in sorted(paths, key=sort_key)
        ]

    def test_output_is_ordered_by_the_layer_stack(self):
        from pipeline.draw.constants import LAYER_STACK
        from pipeline.draw.compositor import composite
        got = composite(self._paths(), "front", self.STYLE, self._palette(), 6.0)
        indices = [LAYER_STACK.index(s.layer) for s in got]
        assert indices == sorted(indices), indices

    def test_an_unresolved_role_raises_rather_than_falling_back(self):
        from pipeline.draw.compositor import composite
        bad = [_path(role="leather", weight="contour", hint="garment")]
        with pytest.raises(KeyError) as exc:
            composite(bad, "front", self.STYLE, self._palette(), 6.0)
        assert "leather" in str(exc.value)

    def test_it_composites_every_view(self):
        from pipeline.draw.constants import VIEWS
        from pipeline.draw.compositor import composite
        for view in VIEWS:
            got = composite(self._paths(), view, self.STYLE, self._palette(), 6.0)
            assert len(got) == len(self._paths()), view

    def test_side_and_front_produce_different_point_data(self):
        from pipeline.draw.compositor import composite
        f = composite(self._paths(), "front", self.STYLE, self._palette(), 6.0)
        s = composite(self._paths(), "side", self.STYLE, self._palette(), 6.0)
        assert [spec.points for spec in f] != [spec.points for spec in s]

    def test_an_empty_input_gives_an_empty_output(self):
        from pipeline.draw.compositor import composite
        assert composite([], "front", self.STYLE, self._palette(), 6.0) == []

    def test_composite_runs_the_occlusion_pass(self):
        from pipeline.draw.compositor import composite

        def limb(x):
            pts = (Vec3(x - 0.1, -0.1, 3.0), Vec3(x + 0.1, 0.1, 3.0),
                   Vec3(x + 0.1, 0.1, 1.0), Vec3(x - 0.1, -0.1, 1.0))
            return Path(points=pts, closed=True, role="skin", weight="contour",
                        layer_hint="body", depth=-x)

        paths = [limb(0.6), limb(-0.6)]
        front = composite(paths, "front", self.STYLE, self._palette(), 6.0)
        side = composite(paths, "side", self.STYLE, self._palette(), 6.0)
        assert len(front) == 2
        assert len(side) == 1

    def test_front_view_output_is_unaffected_by_occlusion(self):
        from pipeline.draw.compositor import composite
        got = composite(self._paths(), "front", self.STYLE, self._palette(), 6.0)
        assert len(got) == len(self._paths())
