# Modeling Operators

## Apply All Booleans — `pipeline.apply_booleans`

Applies every Boolean modifier on every selected mesh object, baking the live boolean cuts into static geometry. Run this before handing off to the animation department — live booleans force constant dependency graph recalculation on every frame update.

**When to use:** After the modeling phase is approved and before layout or animation begins.

**How to use:**
1. Select one or more mesh objects in the viewport.
2. Open **Operator Search** (`F3`) and run **Apply All Booleans**.
3. The status bar reports how many modifiers were applied.

---

## Greebify Selected — `pipeline.greebify`

Scatters instanced mechanical detail objects from the `GreebleDetails` collection across the faces of the active mesh. Scale is randomised between **Min Scale** and **Max Scale**; rotation is clamped to **Rotation Clamp (deg)** around the face normal to maintain a manufactured appearance.

**When to use:** After primary forms are approved. Requires a collection named `GreebleDetails` in the scene containing the detail meshes to instance.

**How to use:**
1. Populate a collection called `GreebleDetails` with the mechanical props to scatter (heat sinks, conduits, panels, etc.).
2. Select the target mesh and make it the **active object**.
3. Open **Operator Search** (`F3`) and run **Greebify Selected**.
4. In the operator panel (bottom-left of viewport) adjust:
   - **Min Scale** / **Max Scale** — scale randomisation range (default 0.8–1.2)
   - **Rotation Clamp (deg)** — maximum rotation away from face normal (default 30°)

---

## Smart Unwrap Selected — `pipeline.smart_unwrap`

UV-unwraps all selected mesh objects using Smart UV Project and warns if any object exceeds the target texel density.

**When to use:** Before texturing or shader assignment. Run on final geometry after all booleans are applied.

**How to use:**
1. Select all mesh objects to unwrap.
2. Open **Operator Search** (`F3`) and run **Smart Unwrap Selected**.
3. In the operator panel adjust:
   - **Texture Size** — reference texture resolution in pixels (default 1024)
   - **Max Texel Density** — objects exceeding this value are listed as warnings (default 10.0)
4. A warning appears in the status bar listing any objects with high texel density.
