<a href="https://sherazahmad720.github.io/roshnai/"><img src="site/img/social.png" alt="Roshnai, Kitabat, Jadeed and Surkhi set in their own letters"></a>

# Roshnai · روشنائی

A free, open-source Urdu font family. The name means *ink*, and comes from *roshni*, light.

**[Try it with your own text](https://sherazahmad720.github.io/roshnai/)** ·
[Compare](https://sherazahmad720.github.io/roshnai/compare.html) ·
[Print](https://sherazahmad720.github.io/roshnai/print.html) ·
[Download](https://github.com/sherazahmad720/roshnai/releases/latest)

| Style | What it is for | Weights |
|---|---|---|
| **Roshnai** | Real Nastaliq for apps, websites and everyday reading | 400 to 700, variable |
| **Roshnai Kitabat** | Old newspaper print: narrow, heavy with ink, rough at the edges; letters vary as you type | Regular, Bold |
| **Roshnai Surkhi** | YouTube thumbnails, reels, posters and animated video; stretches without breaking joins | 400 to 900, variable, plus stretch and slant |
| **Roshnai Jadeed** | Headings, brands and dashboards; soft corners and diamond nuqtas | 100 to 900, variable |

![Native test apps: Roshnai on iOS, Kitabat on Android, Jadeed on iOS, Roshnai on Android](site/img/devices.png)

<sub>Native test apps in the iOS Simulator (iPhone 17) and an Android 16 emulator. Their source is in [tests/devices](tests/devices).</sub>

## Why use it?

- **English and Urdu match.** One size, one weight, one baseline, so `آپ کا OTP کوڈ 4829 ہے` looks like one font.
- **Small labels keep their edges.** At the same 12px setting in a 24px badge, 2 of 24 common labels are cut
  off, against 11 in Noto Nastaliq Urdu.
- **Amounts line up.** Urdu digits share one width in every style except Surkhi.
- **Words can stretch.** Letter spacing does not work for joined Urdu. Surkhi has a real kashida axis.
- **It is free**, for commercial work too, and built and checked in the open.

| You are making | Use |
|---|---|
| An app, a website, anything people read | **Roshnai** |
| A thumbnail, reel, video title or ad | **Surkhi** |
| A logo, brand, heading or dashboard | **Jadeed** |
| News, heritage, a book cover, an invitation | **Kitabat** |

## Thumbnails and animated video

![The word Kamaal stretching and snapping back in Roshnai Surkhi](site/img/surkhi.gif)

Surkhi has three axes made to be animated: `wght` 400 to 900, `KSHD` 0 to 100 (kashida, the joins grow) and
`slnt` 0 to -12.

```css
.title { font-family: "Roshnai Surkhi"; font-variation-settings: "wght" 900, "KSHD" 60; }
```

Making video with Claude, Remotion or HyperFrames? The website has a
[prompt to paste](https://sherazahmad720.github.io/roshnai/#video). For Canva, CapCut or Photoshop, install
`RoshnaiSurkhi-Black`, `-Stretch` or `-Slant` from [`fonts/static`](fonts/static).

## Use it

**Web**

```html
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/sherazahmad720/roshnai@v0.5.0/fonts/web/roshnai.css">
<style>[lang="ur"] { font-family: "Roshnai"; }</style>
```

**Flutter, Android, iOS, React Native:** add the files from [`fonts/static`](fonts/static) as you would
any font. The [website](https://sherazahmad720.github.io/roshnai/#use) has snippets.

Leave line height at the font's own value (1.95 for Roshnai, 1.80 for Kitabat, 1.50 for Jadeed, 1.40 for Surkhi).

## How it compares

![The same Urdu article in Roshnai and in Noto Nastaliq Urdu](site/img/compare.png)

<sub>Both at 18px. Text: [خط نستعلیق, Urdu Wikipedia](https://ur.wikipedia.org/w/index.php?oldid=12145694), shortened, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).</sub>

Measured in Chrome on 24 common app labels, at the font's own line height. The
[compare page](https://sherazahmad720.github.io/roshnai/compare.html) repeats this live in your browser,
and does the same for the other styles.

| At the same font size | Cut off in a 44px button | 32px chip | 24px badge | Line height | Urdu digits line up |
|---|---|---|---|---|---|
| **Roshnai** | **0 of 24** | **0 of 24** | **2 of 24** | **1.95** | **Yes** |
| Noto Nastaliq Urdu | 0 of 24 | 5 of 24 | 11 of 24 | 2.50 | No |
| Gulzar | 2 of 24 | 4 of 24 | 15 of 24 | 2.70 | No |
| Vazirmatn (Naskh) | 0 of 24 | 0 of 24 | 0 of 24 | 1.57 | No |

| With letters matched in size | 44px button | 32px chip | 24px badge | Line height |
|---|---|---|---|---|
| **Roshnai** | **0 of 24** | **0 of 24** | **2 of 24** | **1.95** |
| Noto Nastaliq Urdu | 0 of 24 | 0 of 24 | 3 of 24 | 2.12 |
| Gulzar | 3 of 24 | 15 of 24 | 16 of 24 | 3.01 |
| Vazirmatn (Naskh) | 0 of 24 | 0 of 24 | 0 of 24 | 1.52 |

The second table matters. Fonts at the same setting do not have the same letter size, and part of
Roshnai's advantage at "same size" is simply that its letters are smaller, to match English beside them.
With letters matched, Noto comes close, and a page of text is about the same length. What remains is that
Roshnai works at the size you already use for English, with Inter built in, sturdier thin strokes and
Urdu digits that line up.

**Choose something else** for long literary reading (try Gulzar), for languages beyond Urdu (Noto
Nastaliq Urdu), or when you need the shortest lines (a Naskh such as Vazirmatn, or Jadeed).

## Status

Version 0.5, early. Every build passes about 47,000 automatic checks for joining, dot placement, clipping
and outlines, in HarfBuzz. Native apps
on three iPhone sizes in the iOS Simulator and on an Android 16 emulator cut off none of 24 button labels in Roshnai, Kitabat or Jadeed. It has **not**
yet been tested on physical phones or reviewed by a type designer. Text copied out of PDFs set in the Nastaliq styles
can come out scrambled. [Please tell us](https://github.com/sherazahmad720/roshnai/issues) what you find.

## Build it yourself

With [uv](https://docs.astral.sh/uv/) installed:

```bash
uv sync
```

```bash
uv run python build.py --static
```

```
build.py                   the whole build
sources/font.toml          every tuning decision: size, line height, weight, ink
sources/vendor/            unmodified originals, pinned to exact commits
scripts/adapt.py           tunes Noto for Roshnai and Alexandria for Jadeed, and adds Inter
scripts/kitabat.py         squeeze, ink spread, paper grain and the alternating drawings
scripts/surkhi.py          the headline style and its stretch and slant axes
scripts/soften.py          rounded corners and diamond nuqtas for Jadeed
tests/                     HarfBuzz checks, the Urdu strings they use, and the iOS and Android test apps
site/                      the website
```

What was changed from each original is listed in [docs/CHANGES.md](docs/CHANGES.md). To help, see
[CONTRIBUTING.md](CONTRIBUTING.md).

## Credits and licence

Roshnai exists because others shared their work. The Nastaliq letters are from **Noto Nastaliq Urdu**,
Jadeed's Urdu letters are from **Alexandria** (Mohamed Gaber, Julieta Ulanovsky), and the English letters
and numbers are from **Inter** (Rasmus Andersson). See [AUTHORS.txt](AUTHORS.txt).

Everything here is under the [SIL Open Font License 1.1](OFL.txt): use it anywhere, including commercial
products, change it and share it. The fonts cannot be sold on their own.
