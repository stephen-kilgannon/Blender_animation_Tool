# Rigging Operators

## Build Robot Arm Chain — `pipeline.build_bone_chain`

Creates a 3-bone robot arm hierarchy (upper_arm → forearm → hand) on the active armature with correct pivot points and axis locks for rigid mechanical motion.

**When to use:** Starting a new robotic limb rig from scratch on an armature object.

**How to use:**
1. Add an **Armature** object and make it active.
2. Open **Operator Search** (`F3`) and run **Build Robot Arm Chain**.
3. The armature gains three bones. Enter **Pose Mode** to test rotation — each bone only rotates on its unlocked axes.

---

## Add IK Constraint — `pipeline.add_ik_constraint`

Adds an Inverse Kinematics constraint to a named bone, targeting an object called `IK_Target` in the scene. Moving `IK_Target` drives the whole chain.

**When to use:** After the bone chain is built. Requires an object named `IK_Target` in the scene.

**How to use:**
1. Create an empty (or any object) and rename it `IK_Target`.
2. Select the armature and make it active.
3. Open **Operator Search** (`F3`) and run **Add IK Constraint**.
4. In the operator panel set:
   - **Bone Name** — name of the bone to receive the IK constraint (e.g. `hand`)
   - **Chain Count** — number of bones in the IK chain (default 2)
   - **Iterations** — IK solver iterations (default 500; increase for tighter precision)

---

## Add Expression Driver — `pipeline.add_driver`

Links a property on the active object to a property on a second selected object via a Python expression. Use this to synchronise mechanical parts — e.g. drive a door panel's X location from a control slider's custom property.

**When to use:** When you need one property to automatically follow another across different objects.

**How to use:**
1. Select the **source object** (the one providing the value) first.
2. Shift-select the **target object** (the one being driven) and make it active.
3. Open **Operator Search** (`F3`) and run **Add Expression Driver**.
4. In the operator panel set:
   - **Target Path** — data path on the active object to drive (e.g. `location.x`)
   - **Source Path** — data path on the source object to read (e.g. `["door_open"]`)
   - **Expression** — Python expression evaluated each frame (e.g. `var * 2.5`)
