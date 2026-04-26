# DEVSECOPS Creative Specification

## Core Visual Pillars
- Art Style: Crisp-Line Satirical Sci-Fi.
- Character silhouette rule: expressive, simplified characters against high-detail backgrounds.
- Character line weight: 2.5pt solid black outer contour.
- Internal detail line weight: 1.0pt for folds, seams, and tech detailing.

## Palette System
- The Crew: low-fi tech language, saturated blues, mismatched materials, cyan glows.
- The Corporation: high-fi sterile language, monochromatic greys, whites, polished chrome, aggressive red or magenta glows.
- The World: fluorescent beige, office-carpet grey, institutional decay.

## Technical Delivery Requirements
- Sprite sheets: 12-frame loops for Walk, Run, and Action.
- Emotion map: 6 headshots per subject showing Neutral, Angry, Stressed, Happy, Focused, and Defeated.
- VFX language: blue data-steam for crew technology; red laser-grid for corporate technology.

## Artist Handoff Requirements
- Include front, side, and three-quarter turnaround views for any hero subject.
- Include a silhouette pass that proves the character or machine reads clearly in flat black.
- Include a material and color strip showing base colors, accent colors, wear, and glow behavior.
- Include prop or accessory callouts for any hero tool, wearable tech, or signature object.
- Include one scale reference showing how the subject sits relative to crew members, office furniture, or threats.

## Readability Rules
- Silhouette must read before interior detail.
- Tech glow should support focal points, not flood the entire design.
- Crew designs should feel worn-in and personal; corporate designs should feel clean, controlled, and impersonal.
- The beige office world should remain visually dull so active tech and conflict effects feel disruptive.

## Animation Handoff Notes
- Walk, run, and action loops must preserve the character's core posture and silhouette language.
- Idle poses should communicate role immediately even with effects turned off.
- Accessories must remain readable during motion and should not disappear into the silhouette.
- Action frames should clearly separate blue crew-tech VFX from red corporate-tech VFX.

## Final Art Direction
- The world is boring and grey, but the technology is vibrant and dangerous.
- Preserve the contrast between tired office life and high-speed digital conflict.


## Steve: The Mascot Bot

### Character Function
Steve is the crew-facing machine presence. He should feel homemade, sincere, and a little unstable in the most endearing possible way.

He is an autonomous Libre-Bot and the bridge between cold corporate machinery and the warm human crew.

### Design Language
- DIY home-grown construction.
- Boxy 1990s beige CRT monitor head.
- Repurposed server-chassis torso in metallic grey with visible rivets.
- Industrial hydraulic arms ending in three-fingered claws.
- Single large gyroscopic wheel base that creates a leaning movement silhouette.
- Shapes should feel assembled from practical parts rather than factory-perfect shells.

### Retro-Frankenstein Details
- Add two small antenna wires on top of the monitor, with one slightly bent from wear.
- Place DevSecOps stickers over faded or partially removed corporate logos.
- Add colorful zip-ties bundling exposed arm cables to show Neil's field modifications.
- Include a side-mounted cup holder that can carry a crew drink.
- Chassis scratches should reveal partial legacy warning labels (for example: High Voltage).
- Show a small vented chest window with a visible glowing power core pulse during heavy processing.

### Display Rules
- Glowing cyan phosphor display language (#00FFFF).
- Expressions are 8-bit emoticon driven with no mouth or nose geometry.
- Minimum expression set: default smile, confused, sad, glitch, and red error state.
- Confused state should support symbols like ? ? or o_o with tilt timing.
- Error or anger state should switch the display to red with a dominant X X read.
- Add a faint continuous horizontal scanline pass across the monitor face.
- Pixel read should stay bold and legible from distance.

### Locomotion
- Single gyroscopic tread.
- Wobble-roll movement with spring-like head bob while balancing on the wheel.
- Slight wobble when stopping.
- Idle behavior should occasionally trigger a 360-degree alignment spin of the wheel.
- Movement should feel earnest rather than military.

### Built-In Tools
- Forehead projector lens for team-facing 3D hologram projection.
- Retractable USB tail cable from the back panel for direct hardware jack-in.
- Side speaker grill for bit-crunched synthetic voice output.

### Color And Material Notes
- Crew-side cyan glow language only.
- Exposed fasteners, plastic wear, matte metal, and repair marks are encouraged.
- Keep the base palette worn and muted so screen and core glow remain emotional focal points.

### Deliverables Focus
- Emotion map can reinterpret the six emotions through screen-face icons.
- Walk and run loops should preserve the tread balance and stop-wobble personality.
- Add one reboot micro-sequence that briefly shows legacy boot text before expression return.
- Add one repair-action loop where Steve resolves a fault through physical slap-repair impact.

### Sheet Priorities
- Provide a monitor-head callout showing screen border thickness and pixel density.
- Show the tread and wobble axis clearly in side view.
- Include a simple expression sheet for the CRT face states.
- Add callouts for projector lens, USB tail extension length, and speaker grill placement.

### Technical Specs For Animation
- Keep screen emoticons on a separate animation layer from the CRT housing for rapid expression swaps.
- Reboot sequence should show scrolling BIOS-style text for two frames before returning to default smile.
- Add optional speech-visualization bars at the lower monitor area during speaking beats.



### Steve Mock Up
![Steve Mock Up](image.png)