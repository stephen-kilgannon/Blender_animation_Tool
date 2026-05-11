# Sasha — Corporate Field Agent / Security Lead

## Reference Images
- **Turnaround**: `front.jpeg` (front), `side.jpeg` (side), `back.jpeg` (back)
- **Silhouette**: `silhouette.jpeg`
- **Expressions**: `expressions.jpeg` (3×3 grid — see Expression Map section for cell mapping)
- **Animation target**: `Image_Animation_To_Video.mp4`

## Visual Identity
- **Height**: 5'8" (6.8 heads)
- **Build**: Fit, athletic
- **Role**: Crew lead, security architect, boardroom-to-server-room operator
- **Team**: Crew (cyan palette)

## Art Style Directive
- 2D cel-shaded, consistent with the rest of the show's limited-animation aesthetic.
- Thick, consistent black ink outlines on silhouette and major internal seams.
- High-contrast hard-edge shadows with minimal gradients.
- No noise or props in reference/turnaround renders — neutral medium-grey background only.

## Physical Appearance
- Sharp, symmetrical facial features with high cheekbones and dark arched eyebrows.
- Neutral, professional expression as default.
- Dark brown bob cut, chin-length, with slight volume. Slight inward curve toward the neck on side view.
- Warm olive complexion (#B89870) with hard-edged shadow under jaw and nose.
- Modeling reference stance: neutral A-pose, arms slightly away from torso, hands open facing inward.

## Wardrobe
- **Suit jacket**: Dark blue-grey tailored blazer (#2A3447) — two-button, notched lapels, flap hip pockets; reads as dark navy in most lighting but has a cooler grey-blue cast, not pure navy.
- **Shirt**: Pale ice blue button-down (#B8D0E4), tucked in; collar worn open and relaxed — top button undone. Shirt cuffs visible at jacket sleeve hem.
- **Trousers**: Matching dark blue-grey slim-fit dress slacks with a vertical centre crease down each leg.
- **Footwear**: Dark navy closed-toe medium-heel pumps (#1E2535) — classic professional silhouette.
- **Authority marker**: Small glowing cyan DevSecOps lapel pin — her only jewelry. Not visible in turnaround reference renders; present in close-up/expression contexts.

## Color Blocking
- **Primary**: Dark blue-grey suit (#2A3447) — reads as dark navy, cooler and greyer than pure navy
- **Secondary**: Pale ice blue shirt (#B8D0E4)
- **Skin**: Warm olive tan (#B89870)
- **Accent**: Crew cyan (#00FFFF) on lapel pin and any UI/tech elements
- **Shoes**: Dark navy (#1E2535)
- No tertiary or field-only colours in this variant.

## Turnaround Technical Notes
- **Front**: Perfectly symmetrical stance, clean blazer silhouette dominant.
- **Side**: Slender profile showing slight spinal S-curve; bob curves inward at collar.
- **Back**: Vertical jacket seams from shoulder to waist; hair covers back collar.

## Movement & Personality
- **Walk cycle**: Steady commanding stride, purposeful 8-frame, not rushed.
- **Signature poses**:
  - One hand on hip, tablet held at 45-degree angle — lead/command read.
  - Arms crossed, analysing display — analytical/evaluating read.
  - Pointing while explaining — directive, not aggressive.
- **Energy**: Calm authority, technically confident, unshakeable under pressure.

## Expression Map
Covers: Neutral, Angry, Stressed, Happy, Focused, Defeated.
Source file: `expressions.jpeg` (3×3 grid — individual crops pending).

### Grid layout (expressions.jpeg — temporary until individual files are cropped)
`expressions.jpeg` is a 3×3 grid of head/shoulder panels, read left-to-right, top-to-bottom:

| | Col 1 | Col 2 | Col 3 |
|---|---|---|---|
| **Row 1** | Neutral (¾ left, calm, lips parted) | Surprised (front, eyes wide, mouth open round) | Stressed (¾ right, eyes wide, alarmed) |
| **Row 2** | Happy (¾ left, mouth open, engaged) | Focused (front, brows furrowed, intense) | Angry (¾ right, teeth bared, brows knitted) |
| **Row 3** | Determined (front, stern, mouth closed) | Shouting (front, mouth wide open, aggressive) | Defeated (¾ right, downcast, deflated) |

Pipeline emotions map to: Neutral→R1C1, Stressed→R1C3, Happy→R2C1, Focused→R2C2, Angry→R2C3, Defeated→R3C3.
When using `view_image` on `expressions.jpeg`, locate the target cell using this table.
- Stress and Focused should be the strongest reads.
- Neutral should still carry slight tension — she is never fully off-duty.
- All expressions should keep high cheekbones and jawline shadow consistent.

## Build Target
Sasha's silhouette should immediately read as "commanding professional." The navy suit mass is the primary shape. The cyan lapel pin is the only accent break. Proportions and posture must convey authority without aggression. The bob haircut should be a clear secondary silhouette beat above the blazer collar.
