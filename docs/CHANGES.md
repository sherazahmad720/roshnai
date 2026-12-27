# What was changed from the originals

## Roshnai, from Noto Nastaliq Urdu

- **Size.** Same outlines on a larger em, so 16px Urdu matches 16px Inter.
- **Line height 1.95, not 2.50,** split so that typical text sits in the middle of the line. Very tall
  words can reach into the line above.
- **Strength.** Regular starts at Noto's 445, so hairlines and dots survive small sizes.
- **Numbers.** Latin and Urdu digits each have one width, so amounts line up.
- **Arabic-keyboard input** (`ك ي ه`, `٠-٩`) shows Urdu shapes.
- Letter shapes, joining and dot placement are untouched.

## Roshnai Kitabat, from Roshnai

- Ink spread that fills hairlines and softens corners, and a slow drift so no edge is perfect.
- Two more drawings of every letter, dealt out in turn by the `calt` feature. Positions are identical to
  Roshnai, and a check enforces it.
- The letters are Noto's; they are not copied from any historical katib.

## Roshnai Jadeed, from Alexandria

- **Numbers.** The Urdu shapes of ۴ ۶ ۷ are the default, and digits have one width.
- **Full stop.** A real ۔ dash instead of an English period.
- **Choti he.** A drawn hanging hook replaces the small comma under `ہـ`.
- **gaf.** Alexandria's upper bar crumples between Regular and Black, because its Black master starts that
  contour at a different corner. Fixed here.
- Latin replaced by Inter. Line height is 1.50.
