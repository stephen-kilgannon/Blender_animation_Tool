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

Production format: short self-contained shots assembled and stitched into episodes. Each shot is an atom — independently renderable, independently testable. Episodes are sequences. This keeps the pipeline scalable and lets the show grow incrementally without requiring a full episode to be finished before anything ships.

---

## Part 2: Pipeline Roadmap

The pipeline's job is to make the show producible by a small team (or a well-instructed agent). Every creative decision should eventually be expressible as a config change. New character = JSON entry. New scene layout = JSON entry. New shot = JSON entry.

---

### Current State

| Phase | Status | What it delivers |
|-------|--------|-----------------|
| Phase 1 | ✅ Complete | 9 procedural Grease Pencil characters, registry-driven, all tests passing |
| Phase 2 | ✅ Complete | Full character renders — turnarounds, silhouettes, 6 emotions per character |
| Phase 3 | ✅ Complete | Config-driven scenes, idle animation loops, Blender-validated playback |

**Phase 3 — done:**
- Config-driven scene assembly (`scene_builder.py`) — camera, resolution, world baked into `.blend`
- `shot_expander.py` — cartesian-product `vary` blocks expand shot templates into concrete scenes
- 7 scenes rendering: `office_scene_01` + 6 `crew_solo` variants across storyboard/dramatic profiles

**Phase 3 — complete:**
- `gen_animation_clips.py` — sinusoidal idle loops (breathing, weight shift) baked into `library/animations_library.blend`
- `inspect_scenes.py` + `validate_animation.py` — Blender validation gates confirm animation plays in assembled scenes; wired into `build_all.py`

---

### Phase 4 — Production Tooling

The infrastructure that turns assembled scenes into a manageable production.

- **Kitsu integration** — production tracking via gazu SDK; shot filename/path formatters; standard `.anim` / `.fx` / `.lighting` collection hierarchy in scene files; server sync so shot status is tracked centrally
- **Procedural camera tools** — Follow Path constraint rigs, Damped Track, dolly zoom operator; enables cinematic camera moves without manual keyframing
- **Video export** — stitch rendered shot sequences into episodes via FFmpeg; configurable from shot list
- **More scene layouts** — action sequences, confrontation layouts, HQ apartment interiors, field locations; all additive JSON entries in `layouts_registry.json`

---

### Phase 5 — Full Production Pipeline

The pieces that make the show watchable as a finished product.

- **Dialogue and audio** — lip sync pipeline, subtitle export, audio track assembly per shot
- **Compositing** — post-processing and colour grading per render profile; visual consistency across shots
- **Antagonist expansion** — new villain archetypes (black hats, corporate bureaucrats, rogue AI) as registry-driven characters; same procedural pattern as the crew, no Python changes required
- **Environment backgrounds** — server room, street exterior, HQ apartment, office interior; assets that match the poster aesthetic (dark, moody, tech-heavy)

---

### Phase 6 — Scale & Community

- **Community antagonists** — the show's antagonist roster is open; anyone from the robotics and software space can become a villain; new antagonist = JSON entry only
- **Episode assembly automation** — shot sequencing driven from Kitsu, auto-stitch to final video with titles and credits
- **Extended character roster** — additional crew or recurring characters added the same way: one registry entry, full procedural build

---

### Guiding Principles

1. **Config-driven everything** — a new shot, layout, render profile, or character requires only a JSON edit; no Python changes
2. **Short shots as atoms** — every shot is independently renderable and reviewable; episodes emerge from stitching
3. **The pipeline serves the show** — every technical decision is justified by what the show needs to produce
4. **Testable at every layer** — pure Python logic tested directly; bpy-dependent code patched in tests; 445 tests and growing
