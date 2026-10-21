# DevSecOps: The Animated Series — Vision

---

## Part 1: Creative Vision

### Premise

DevSecOps is a branch of the international white hat hacking collective — five people who met in college, bonded over robotics and software, and never really stopped. They operate out of an apartment in the centre of town (one they eventually bought from the letting agent after a few successful operations), running bug bounties, probing corporate systems for flaws, and occasionally going on the offensive when the cause is worth it. Each of them has a day job inside the corporate world they also fight against. That tension is the show.

The group's income comes primarily from bug bounties — exploiting systems on request to help owners find and patch vulnerabilities. Trevor supplements this with proactive disclosure: finding exploits independently, informing the company, and charging a fee. It doesn't always land, but when it does it lands big.

---

### The World

The show lives at the intersection of corporate tech, cybersecurity, and underground hacker culture. The world is recognisable — open-plan offices, server rooms, government contractors, AI infrastructure — but heightened, satirical, and seen through the eyes of people who know exactly how fragile all of it is.

Antagonists are not a fixed cast. They're drawn from the software and robotics space: black hat hackers, corporate bureaucrats protecting bad systems, rogue AI, enforcement arms of organisations that don't like being exposed. Anyone in that world can become an obstacle or an enemy. New antagonists are as easy to add as a JSON entry.

---

### The Crew

**Sasha** — Operations lead. The original instigator of the group. Institutionally minded with a sharp business instinct; she keeps the operation running and the contracts coming in. In the corporate world she works for a Fortune 500 software company. The work is fine. The satisfaction isn't there. DevSecOps is where she actually builds things that matter.

**Trevor** — Offensive specialist. English exchange student with a history of grey-area hacking — as a minor he broke into a software provider's network to demonstrate a flaw the company had ignored. They didn't appreciate it. He's financially independent from an early bitcoin position and has no need to participate in the corporate world, which is probably for the best. He's the one who goes looking for trouble before trouble comes looking.

**Lynx** — Software and cyber warfare. South Korean exchange student, full scholarship, immensely gifted. How she found the group: she was running her own research on the college network and discovered a mole in the system. The mole was DevSecOps. She didn't report them. She joined them. Now works for a private government contractor in a role that isn't publicly described — somewhere in the space between offensive and defensive cyber operations.

**Neil** — Infrastructure and automation. Lives and breathes systems engineering. Runs a home lab that rivals serious archives. Deeply, practically paranoid about surveillance — he covers his trail with a thoroughness that has saved the group more than once. Built Steve. Constantly maintains Steve. Knows Steve will probably never be finished.

**Steve** — Neil's AI bot. Not really intelligent. Built from Neil's own data sets to assist the group; genuinely insightful on specific questions, confidently wrong on most others. Always being updated. Neil gave him a good sense of humour, which means that when Steve isn't producing noise he's usually producing a smile. Steve is a work in progress. Steve is always a work in progress.

---

### The Antagonists

The corp faction is a roster of archetypes, not a fixed team:

- **Black hats** — hackers operating for profit, political leverage, or chaos (Cryptolocker)
- **Corporate bureaucracy** — the organisations protecting bad systems with process and paperwork (Auditor, Syndicate)
- **Enforcement** — the muscle that arrives when an operation is noticed (Enforcer)
- **Rogue AI / automated systems** — infrastructure that has been turned against its users
- **Anyone from the robotics and software space** — the show's world is the audience's world; antagonists should feel familiar

---

### Tone & Format

Satirical sci-fi. The humour comes from recognition — the audience is people who work in tech and robotics, who know what a bug bounty is, who've sat in the same open-plan offices, who understand why Neil's paranoia is completely reasonable.

Production format: short character segments, stitched into episodes outside this pipeline. A segment is an atom — characters looking, moving, emoting and interacting, independently renderable, independently testable. Stitching, backgrounds, sound and edit are done downstream by hand. This keeps the pipeline focused on the one thing that is hard to do by hand at scale: on-model characters in motion.

---

## Part 2: Pipeline Roadmap

The pipeline is a **character engine**. Its job is to produce segments of the show's characters — how they look, move, emote, evolve and interact — that are on-model in every frame and ready to stitch. Scenes, backgrounds, sound, edit and episode assembly are not its job; they happen downstream.

Every character decision is a registry change. New character = JSON entry. New look = JSON entry. New pose, motion clip or interaction = JSON entry. Only a new shape primitive is Python.

---

### Stage 1 — Primitive Draw Engine ✅ Complete

Every character is a composition of registry parts drawn by eight shape primitives over a 3D skeleton: body parts, wardrobe pieces, face features, hair and emotions, all JSON. Front, side and quarter views are drawn from one skeleton. All nine characters build through it; the legacy template path is deleted. Details: `CLAUDE.md` Phase Status (Primitive Draw Engine Phases 0–6).

### Stage 2 — Look and Feel ⏳ In progress

Each character matches its own reference images in `characters/<name>/`.

- **Reference measurement system** — exact comparison of any render against any character's reference images (landmarks, regions, multi-view 3D targets), mapped to the registry keys that move each error; a grounding tool used alongside visual review, with a regression ratchet. Spec: `docs/superpowers/specs/2026-10-21-reference-measurement-design.md`.
- **Tier C quality lift** — faces, arms and hands, per-character identity and the full emotion range brought to the visual bar, registry-first. Spec: `docs/superpowers/specs/2026-10-21-tier-c-quality-lift-design.md`.

### Stage 3 — Poses

Any pose from registry data: hands on hips, arms crossed, sitting, pointing, leaning, slumped. A pose is joint positions on the 3D skeleton; the primitives redraw around it. This is where primitives are strengthened for bent limbs, self-overlap and foreshortening. The measurement system extends to pose references so characters stay on-model off the turnaround.

### Stage 4 — Motion

Poses over time: keyframes with timing and easing, and a library of reusable clips (idle, walk, gesture, react) layered with the emotion system. Motion checks join the measurement system: proportions held across frames, no popping or jitter, no parts passing through each other. Open design question for this stage: redraw each frame from the skeleton, or a cut-out rig (one layer per part, bone-driven) for in-betweens.

### Stage 5 — Interaction

Two or more characters in shared space: correct front-to-back layering between characters, eye lines, relative placement and contact (handshake, hand on shoulder, shove, handing over an object).

### Stage 6 — Segment Output

A segment is rendered as a frame sequence or video with a transparent background, framed by a simple segment camera, ready to composite and stitch. Defined by a segment registry entry: which characters, which looks, which clips and interactions, how long.

### Evolution

The character roster grows the same way it was built: new crew, recurring characters and antagonists from the robotics and software world are registry entries, measured against their own reference images from day one.

### Existing scene tooling

The Phase 3 scene assembly (`scene_builder.py`, `shot_expander.py`, `registry/scenes/`, render profiles, idle loops) predates this focus. It stays as-is until Stage 6, which decides what of it the segment output reuses and what is retired. Kitsu integration, scene layouts, episode assembly, dialogue and compositing are out of scope.

---

### Guiding Principles

1. **Config-driven everything** — a new character, look, pose, clip or segment requires only a JSON edit; no Python changes
2. **Segments as atoms** — every segment is independently renderable and reviewable; episodes are stitched downstream
3. **The pipeline serves the characters** — every technical decision is justified by on-model characters in motion
4. **Grounded in the references** — each character's own images are the target; measurement and visual review together decide
5. **Testable at every layer** — pure Python logic tested directly; bpy-dependent code patched in tests
