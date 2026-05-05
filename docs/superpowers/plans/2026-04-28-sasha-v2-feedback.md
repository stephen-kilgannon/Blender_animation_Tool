# Sasha V2 Implementation Plan — Technical Review

**Plan Document:** `docs/superpowers/plans/2026-04-28-sasha-character-generation-v2.md`  
**Review Date:** 2026-04-28  
**Status:** APPROVED with required clarifications before Task 1 execution

---

## Executive Summary

The implementation plan demonstrates strong engineering practices including test-driven development, phase gating, and visual validation workflow. Three critical issues require resolution before execution begins.

---

## Strengths

**Test-Driven Development**
- All tasks follow failing-test-first methodology
- 23 new tests for gen_sasha_body.py (Tasks 1-3)
- 10 tests for costume_pieces.py (Tasks 6-7)
- Automated regression detection via full test suite runs

**Phase Gating**
- Task 5 implements hard gate blocking Phase B until Phase A passes visual review
- Prevents cascade failures from building costumes on incorrect body foundation
- Explicit pass criteria: body silhouette reads as organic human, proportions match reference

**Risk Mitigation**
- gen_humanoid_template.py explicitly unchanged
- Other 8 characters protected from Sasha-specific changes
- Granular commit structure (10 tasks = 10+ commits) enables surgical rollback

**Quality Assurance**
- Human visual review at Tasks 5 and 10
- Comparison against reference images with numerical scoring
- Iteration guidance table maps issues to specific code locations
- Self-review checklist maps all 15 spec requirements to implementation tasks

---

## Critical Issue: Costume System Architecture Conflict

**Problem Statement**

The implementation plan contains contradictory approaches for costume piece handling:

1. Registry schema defines individual piece names:
   ```json
   "pieces": ["office_blazer", "office_shirt_detail", "office_trousers", ...]
   ```
   This implies pieces exist as separate objects in costume_library.blend that will be appended.

2. Task 8 `build_costume_variants()` implementation calls drawing functions directly:
   ```python
   draw_func(frame, lm, gp_data)
   ```
   This renders costume geometry inline without using costume_library.blend.

3. Task 7 creates `gen_costume_library.py` that generates costume_library.blend, but no code reads from this file.

**Impact:** Build step generates unused file. Registry contains unused configuration data.

**Resolution Options**

**Option A: Inline Rendering (Recommended)**
- Remove gen_costume_library.py from Tasks 7-8
- Remove costume_library build step from build_all.py (Task 8)
- Simplify registry to variant-level configuration:
  ```json
  "costumes": {
    "office": {"frame": 1},
    "field": {"frame": 20}
  }
  ```
- Retain direct drawing function calls in build_costume_variants()

**Advantages:** Simpler implementation, fewer transformation/alignment bugs, faster iteration cycle

**Option B: Library Append Architecture**
- Retain gen_costume_library.py
- Rewrite build_costume_variants() to append objects from costume_library.blend
- Implement landmark-to-object translation logic
- Retain registry "pieces" array

**Advantages:** Enables costume piece reuse across characters, matches original design spec intent

**Required Action:** Team decision on Option A vs B before Task 1 execution.

---

## Required Clarification 1: head_count Parameter Flexibility

**Issue:** Task 4 registry update hardcodes `head_count: 6.8` based on character_spec.md. Task 5 Phase A visual review may determine this value produces incorrect proportions.

**Current Iteration Table (Task 5 Step 6):**
```
| Issue | Where to fix |
| Torso too narrow/wide | waist_x, hip_x multipliers in compute_landmarks |
| Legs/arms wrong shape | leg_w/arm_w offsets in _add_leg/_add_arm |
```

**Missing Entry:**
```
| Body too short/tall overall | head_count in registry (test range 6.5-7.0) |
```

**Required Action:** Add head_count adjustment guidance to Task 5 documentation before execution.

---

## Required Clarification 2: Emotion Frame Integration

**Issue:** Plan states "The existing emotion_frames.py system copies and offsets face strokes to generate all 6 emotion keyframes — no changes needed to emotion_frames.py."

**Unanswered Questions:**
1. Where is emotion_frames.py invoked in the pipeline?
2. Is it already integrated in existing assemble_characters.py code?
3. Does it require explicit call after costume variants are built?
4. Will it correctly process the new `face` layer from gen_sasha_body.py?

**Required Action:** Verify emotion_frames.py integration point and compatibility with new face layer structure before Task 3 execution.

---

## Accepted Limitation: Geometry Test Coverage

**Current Test Pattern (Task 6):**
```python
def test_draw_office_blazer_creates_strokes():
    # ...
    assert mock_frame.drawing.add_strokes.call_count >= 2
```

**Limitation:** Tests verify stroke count only, not coordinate accuracy. Costume pieces drawn at incorrect positions will pass automated tests.

**Mitigation Strategy:** Visual review gates (Tasks 5, 10) serve as primary quality validation. Coordinate-level tests would be brittle (break on every proportion adjustment) and high maintenance cost.

**Decision:** Accept current test coverage level for MVP. Visual iteration loop provides sufficient quality assurance.

---

## Pre-Execution Checklist

Before Task 1 execution, complete the following:

1. **Architectural Decision:** Select Option A (inline) or Option B (library) for costume system
2. **Documentation Update:** Add head_count adjustment to Task 5 iteration table
3. **Integration Verification:** Confirm emotion_frames.py call site and compatibility
4. **Environment Setup:**
   ```bash
   git add -A
   git commit -m "Add wardrobe_variants and reference tracking"
   git checkout -b feature/sasha-v2-organic-body
   ```
5. **Baseline Validation:** Execute `pytest tests/ -v` and confirm all 302+ tests pass

**Approval Gate:** All 5 checklist items must be completed before Task 1 begins.

---

## Implementation Sequence

**Phase A: Body Foundation (Tasks 1-5)**
1. compute_landmarks() pure Python implementation
2. Body outline stroke functions (head, neck, torso, arms, legs)
3. Face features, power bob hair, debug landmarks, build_sasha_body()
4. Assembler body_template support, registry update, build integration
5. **HARD GATE:** Phase A visual review (must pass all criteria)

**Phase B: Costume System (Tasks 6-9)**
6. Office costume piece drawing functions
7. Field costume pieces (+ gen_costume_library.py if Option B selected)
8. build_costume_variants() implementation, registry costumes block
9. Variant-aware render pipeline for office/field frames

**Phase C: Final Validation (Task 10)**
10. End-to-end build pipeline execution, comprehensive visual review against all references

**Estimated Timeline:** 5-6 working days (Phase A: 2-3 days, Phase B: 2 days, Phase C: 1 day)

---

## Approval Status

**Technical Review:** APPROVED  
**Execution Authorization:** PENDING completion of Pre-Execution Checklist

Once checklist items 1-5 are completed, plan is cleared for immediate execution starting with Task 1.
