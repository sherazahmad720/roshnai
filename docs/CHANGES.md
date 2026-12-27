# What was changed from the originals

## Roshnai, from Noto Nastaliq Urdu

- **Size.** Same outlines on a larger em, so 16px Urdu matches 16px Inter.
- **Line height 1.95, not 2.50,** split so that typical text sits in the middle of the line. Very tall
  words can reach into the line above.
- **Strength.** Regular starts at Noto's 445, so hairlines and dots survive small sizes.
- **Numbers.** Latin and Urdu digits each have one width, so amounts line up.
- **Arabic-keyboard input** (`ك ي ه`, `٠-٩`) shows Urdu shapes.
- **Word gaps.** Noto adds space before a kaf or gaf that starts a piece of text. Android lays text out word
  by word, so every such word got a double gap there. Removed. The long stroke can now reach slightly
  past the start of a line, so give text a little side padding.
- Letter shapes, joining and dot placement are untouched.

## Roshnai Kitabat, from Roshnai

- **Narrower** by a fifth, as a katib squeezed his hand to fit the column. English keeps its width.
- **Ink and paper.** Strokes start from Roshnai's heavier weights and spread; edges are nudged unevenly, like
  stone printing. Line height is 1.80.
- Two more drawings of every letter, dealt out in turn by the `calt` feature. Positions match
  Roshnai's, narrowed, and a check enforces it.
- The letters are Noto's; they are not copied from any historical katib.

## Roshnai Surkhi, from Alexandria

- **Heavier, narrower, taller.** Black is pushed 20% further, then squeezed to 78% and drawn 16% taller.
- **Stretch.** The `KSHD` axis lengthens every joining stroke by the same step, so words grow and stay joined.
- **Slant.** The `slnt` axis leans the letters up to 12 degrees.
- **Dots** are large diamonds, because dots decide whether a tiny word can be read.
- Same Urdu numbers, full stop, hook and gaf repairs as Jadeed. Latin is Inter, narrowed.

## Roshnai Jadeed, from Alexandria

- **Corners** are rounded, in the Urdu and in Inter, more so as the weight grows.
- **Nuqtas** are pen-made diamonds instead of round dots.
- **Numbers.** The Urdu shapes of ۴ ۶ ۷ are the default, and digits have one width.
- **Full stop.** A real ۔ dash instead of an English period.
- **Choti he.** A drawn hanging hook replaces the small comma under `ہـ`.
- **gaf.** Alexandria's upper bar crumples between Regular and Black, because its Black master starts that
  contour at a different corner. Fixed here.
- Latin replaced by Inter. Line height is 1.50.
