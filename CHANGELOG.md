# Changelog

One-sentence summaries of significant commits.

## 2026-05-16 (Phase 3: Config-driven scenes)

**fe44e51** - Config-driven diverse scenes complete: four-layer JSON config system (layouts_registry, render_profiles, shots_registry, animations_registry) drives scene assembly; new `pipeline/shot_expander.py` expands shot templates with cartesian-product `vary` blocks; `scene_builder.py` bakes render profile (camera/resolution/world/engine) into .blend files; `render_scenes.py` simplified to open-and-render; 7 scenes generated (1 office_row + 6 crew_solo variants across storyboard/dramatic profiles), 445 tests passing.

## 2026-05-16 (Phase 3: Scene renderer)

**56bc033** - Phase 3 scene renderer complete: new `pipeline/render_scenes.py` opens assembled scene .blend files and renders their full frame range as PNG sequences to `output/<shot_name>/`, wired into `build_all.py` as final render step, 5 new tests (439 total passing).

## 2026-05-15 (Phase 2 close)

**d061ef9** - Phase 2 close complete: 20 diag scripts removed, emotion_frames.py deleted (dead code), hair library improved.  
**b4089dc** - Emotion expression redesign: per-region face layers (face.base/brows/eyes/mouth), _EMOTION_SPECS data dict, rewritten _brows/_eyes/_mouth with dramatic offsets and distinct mouth shapes — all 6 emotions now clearly distinct at 512px.  
**8b40a77** - docs: design spec for Phase 2 close — emotion reimagination, hair verification, diagnostic cleanup.

## 2026-05-11 (character registry & pipeline overhaul)

**91bfbac** - Correct all 9 character registry entries to new rich-object schema: hair dicts, accessories as dicts with attach points, signature_fx, costume colors moved into costume blocks, fixed head counts, bot locomotion field replacing wheel_base.  
**85033b8** - Update assembler to consume new schema: validate on entry, read hair/accessories as dicts, apply costume colors from costume block, add apply_signature_fx, bot dispatch on bot_class.  
**785580a** - Add gen_heavy_mech_template.py: safe-chassis body, industrial-lock head, tank treads — Cryptolocker bot template.  
**1395541** - Update attach_hair and attach_accessory to accept rich config dicts ({style,color} and {type,color,attach}).  
**c5a0402** - Add 13 new prop drawers to gen_props_library (hip_pouch, laptop_bag, lanyard, wallet_chain, lapel_pin, glasses, clipboard, compliance_shield, tablet, armor_plating, pitch_device, id_badge, coiled_cable).  
**c5e49f6** - Add tousled, undercut, styled, bob hair drawers to gen_hair_library; rename power_bob→bob.  
**4da24e0** - Extend gen_params: broad_athletic/average build variants, attach→bone map replacing old accessory bones, new hair styles, locomotion replacing wheel_base.  
**b4f3ce4** - Add character schema validation module with VALID_* constants and validate_character() for humanoid and bot archetypes.  

## 2026-05-11

**045df70** - Proportional template segments, retire gen_sasha_body, add skin_tone + face_scale params (Sasha pilot); fix layer.name in apply_face_scale.  
**0be09e6** - Fix costume layer empty frames at side/quarter angles and re-centre cameras at Z=2.5 so the character fills the frame correctly.  
**4064c5e** - Fix silhouette override to material level (was zeroing stroke fill_opacity, killing emotions and field fills); add fill frames at field costume positions 31/40/50.  
**cbe9151** - Fix layer order (hair behind skin), costume landmarks at 5.0 heads, ortho_scale 7.0.  
**0a441b3** - Fix assembler slot map, template routing, emotion guard; registry Sasha to humanoid_template.  
**7e1b610** - render_batch: per-angle frame scrubbing (front=base, side=base+9, quarter=base+19).  
**b748b4f** - Rewrite gen_humanoid_template with 8-layer GP, per-angle frames, face expressions.

## 2026-05-03

**f52bf20** - Merge Sasha V2: landmark-driven body, office/field costume variants with layer-based switching, per-emotion face drawings, fixed render pipeline (EEVEE world background, orthographic cameras, duplicate GP object cleanup).

## 2026-04-29

**c4819fc** - Add `build_costume_variants()` to assembler, costumes block to Sasha registry, and costume_library build step.

## 2026-04-28

**cf04e0e** - Add costume variant system and clean reference images for Sasha

## 2026-04-27

**54f5c41** - Update CHANGELOG with recent commits  
**2b31a3e** - Add CHANGELOG workflow to CLAUDE.md  
**551d0ef** - Add self to CHANGELOG  
**b3b39bb** - Update CHANGELOG with all recent commits  
**7d7355a** - Reorganize world references into environments/ and add CHANGELOG  
**5352ce3** - Add comprehensive environment and character profiles for DEVSECOPS  
**9ba8a12** - Add visual quality feedback system and character references

