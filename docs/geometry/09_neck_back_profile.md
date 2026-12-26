# Neck-back D profile

The first Wizard-inspired neck-back profile uses a superellipse rather than a
semicircle. This produces a flatter center and fuller shoulders associated
with a thin D shape.

```text
(|x| / half_width)^n + (|depth| / center_depth)^n = 1
```

The exponent `n` (`neck_profile_exponent`) sets the shape:

| Exponent | Shape |
| ---: | --- |
| 1.2 (`MIN_PROFILE_EXPONENT`, the least) | a sharp V |
| 1.5 | a soft V |
| 2 | a round C, half an ellipse |
| 3–4 | a fuller, flatter D or U |

Prototype001 started with an exponent of `3.5` and now has `2.0`. This is
deliberately a parameter, not a claim to duplicate a proprietary profile. A
V has less wood at the shoulders at the same center depth, and so under the
edges of the truss rod's channel: the neck is made thicker where that would
leave less than `TRUSS_ROD_MIN_FLOOR` (1 mm, `first_fret_thickness_needed()`).

The neck taper determines the local widths:

| Station | Width | Wood depth |
| --- | ---: | ---: |
| Fret 1 | approximately 43.047 mm | 17 mm |
| Fret 12 | approximately 51.333 mm | 19 mm |

```python
from cncguitarwizard.geometry.neck import (
    NeckOutline,
    NeckProfileStations,
)

outline = NeckOutline(609.6, 24, 42.0, 56.0, 56.0, 63.0)
stations = NeckProfileStations(outline, 17.0, 19.0, exponent=3.5)
```

The physical test block should be used to adjust the exponent and shoulder
feel before the value is approved for a complete neck.
