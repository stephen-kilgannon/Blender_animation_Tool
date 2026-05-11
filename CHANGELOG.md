# Changelog

One-sentence summaries of significant commits.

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

