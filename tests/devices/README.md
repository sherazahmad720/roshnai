# Device tests

Two small native apps that show each font in a realistic screen, and measure whether 24 common labels fit a
44-point button. Results so far, version 0.4.0:

| Where | Labels cut off, all six cuts |
|---|---|
| iOS 26.3 Simulator, iPhone 16e (smallest) | 0 of 24 |
| iOS 26.3 Simulator, iPhone 17 | 0 of 24 |
| iOS 26.3 Simulator, iPhone 17 Pro Max (largest) | 0 of 24 |
| Android 16 emulator, Pixel 8 | 0 of 24 |

Results from real phones are very welcome.

**iOS.** Copy the needed files from `fonts/static` into `ios/App/Fonts`, open `ios/RoshnaiTest.xcodeproj` and
run. On a phone, choose your own team under Signing. The app photographs its own screens and saves them, with
`result.json`, in its Documents folder. Tap to change screen.

**Android.** The app is one Java file with no libraries. Put the fonts in an `assets` folder and build it with
`aapt2`, `javac` and `d8`, or paste `Main.java` into an empty Android Studio project. Pass `--ei page 1` or `2`
for the other screens; measurements go to the log under `ROSHNAI`.
