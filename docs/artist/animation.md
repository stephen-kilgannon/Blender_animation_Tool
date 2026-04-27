## Animation Operators

## Insert Keyframes — `pipeline.insert_keyframes`

Inserts a keyframe on the active object at the current frame. Supports two modes: **safe mode** (evaluates all constraints and drivers, slower) and **bulk mode** (writes directly to the F-Curve array, faster for large datasets).

**When to use:** Programmatic keyframe insertion from a script or when animating data-driven motion. For standard hand-animation use Blender's built-in `I` key.

**How to use:**
1. Select and activate the object to keyframe.
2. Move the playhead to the desired frame.
3. Open **Operator Search** (`F3`) and run **Insert Keyframes**.
4. In the operator panel set:
   - **Data Path** — property to key (e.g. `location`, `rotation_euler`, `["custom_prop"]`)
   - **Use Bulk Mode** — enable for large-scale keyframe batches (skips constraint evaluation)
   - **Interpolation** — `LINEAR` for mechanical motion, `BEZIER` for organic motion

---

## Build Camera Rig — `pipeline.build_camera_rig`

Attaches a camera to a curve using **Follow Path** (the camera tracks the curve tangent) and **Damped Track** (the lens stays soft-locked on the curve origin, simulating crane weight). The result is a smooth, physically plausible arc shot.

**When to use:** Setting up any programmatic fly-through or crane shot. Requires one camera and one curve selected.

**How to use:**
1. Add a **Bézier or NURBS curve** defining the camera path.
2. Add a **Camera**.
3. Select both (camera + curve) in the viewport.
4. Open **Operator Search** (`F3`) and run **Build Camera Rig**.
5. In the operator panel set:
   - **Path Offset** — starting position along the curve (0.0 = start, 1.0 = end)
6. Animate the **Evaluation Time** on the curve to move the camera along the path.

---

## Dolly Zoom — `pipeline.dolly_zoom`

Keyframes a Hitchcock/Vertigo dolly zoom effect: the focal length shifts between two values over a frame range while the camera moves along its path, creating a parallax-distortion effect.

**When to use:** Cinematic dramatic reveals or scale-establishing shots. Apply after building the camera rig.

**How to use:**
1. Select the camera and make it active.
2. Open **Operator Search** (`F3`) and run **Dolly Zoom**.
3. In the operator panel set:
   - **Start Frame** — frame where the effect begins
   - **End Frame** — frame where the effect ends
   - **Start Focal Length (mm)** — initial focal length (default 50 mm)
   - **End Focal Length (mm)** — final focal length (default 24 mm; go lower for a more extreme effect)
