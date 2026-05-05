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
- Medium/olive complexion with hard-edged shadow under jaw and nose.
- Modeling reference stance: neutral A-pose, arms slightly away from torso, hands open facing inward.

## Wardrobe
- **Suit jacket**: Dark navy blue two-button tailored blazer (#003366) with notched lapels and flap hip pockets.
- **Shirt**: Light cerulean blue button-down, tucked in, stiff collar.
- **Trousers**: Matching dark navy slim-fit dress slacks with a vertical centre crease down each leg.
- **Footwear**: Dark charcoal or black closed-toe high-heel pumps.
- **Authority marker**: Small glowing cyan DevSecOps lapel pin — her only jewelry.

## Color Blocking
- **Primary**: Dark navy (#003366)
- **Secondary**: Cerulean blue shirt
- **Accent**: Crew cyan (#00FFFF) on lapel pin and any UI/tech elements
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
