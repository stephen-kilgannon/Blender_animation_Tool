# Sasha — Phase 4.5 Shape Pass Log

| # | Change | front IoU | side IoU | front palette | side palette | notes |
|---|--------|-----------|----------|---------------|--------------|-------|
| 0 | Baseline (145a786) | 0.8718 | 0.8479 | 37.50 | 92.16 | |
| 1 | Overlay roles (.shadow, .hi, glow) stroke in their own colour | 0.8715 | 0.8481 | 38.27 | 91.41 | Under-eye, nose line, lip shadow and garment suit.shadow seams now draw as thin lines. Seams read slightly heavy in places (nose line, ear edge ticks); not tuned here. |
