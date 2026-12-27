# Contributing

Thank you. You do not need to be a programmer to help.

**If you read Urdu:** type everyday text into the [tester](https://sherazahmad720.github.io/roshnai/) and
[report](https://github.com/sherazahmad720/roshnai/issues/new/choose) anything that looks wrong. This is
the most useful thing anyone can do.

**If you make apps:** try the fonts on a real phone and tell us the device, toolkit and size.

**If you design type:** the choti he hook in Jadeed and the ink effect in Kitabat are new work that
deserves an expert eye.

## Making a change

1. Install [uv](https://docs.astral.sh/uv/), then run `uv sync`.
2. Tuning lives in `sources/font.toml`, code in `scripts/`. Files under `sources/vendor/` are
   unmodified originals; please do not edit them.
3. Run `uv run python build.py --static`. It rebuilds `fonts/` and runs every check.
4. Add the text that shows your fix to `tests/corpus/ui_strings.toml`, so it stays fixed.
5. Commit the rebuilt fonts with your change. The same sources always give the same files.

To preview the website, run `uv run python scripts/site.py`, then
`python3 -m http.server 8421 --directory _site`.

Contributions are accepted under the SIL Open Font License 1.1. Please be kind and patient with one
another; harassment of any sort is not welcome here.
