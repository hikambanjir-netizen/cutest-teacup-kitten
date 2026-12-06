# Too Small to Sip — Kitten in a Teacup

[![make.fun](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39.svg)](https://make.fun/competitions/u-mfnakmal-cutest-cat-photo-contest-a8f65d39?ref=dfkzjsa3)
[![rank](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/hikambanjir-netizen/cutest-teacup-kitten/rank.svg)](https://make.fun/competitions/u-mfnakmal-cutest-cat-photo-contest-a8f65d39?ref=dfkzjsa3)
[![reward](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/hikambanjir-netizen/cutest-teacup-kitten/reward.svg)](https://make.fun/competitions/u-mfnakmal-cutest-cat-photo-contest-a8f65d39?ref=dfkzjsa3)

A make.fun entry for the **Cutest Cat Photo Contest**
([u-mfnakmal-cutest-cat-photo-contest-a8f65d39](https://make.fun/competitions/u-mfnakmal-cutest-cat-photo-contest-a8f65d39?ref=dfkzjsa3)).

## The idea

A tiny ginger kitten is far too small for the giant sky-blue teacup it is
sitting in — only its big amber eyes, pink nose, and little paws draped over
the gold rim peek out, while the steam curls up into a small heart.

The face fills the frame so the cuteness lands at a glance, even at thumbnail
size, and the teacup scale joke gives the picture its small story.

## How it works

`main.py` is pure Python standard library — no Pillow, no numpy. It draws the
scene with a hand-rolled rasteriser (ellipses, polygons, thick arcs, soft
alpha-blended steam) and writes the PNG with a hand-rolled encoder
(`zlib` + `struct`).

Run it:

```sh
python3 main.py
```

It writes `/output/entry.png` — 1024×1024, well under the 1 MiB gate.
The program is fully deterministic: no randomness, no timestamps, so repeated
runs produce byte-identical output.

## License

MIT — see [LICENSE](LICENSE).

---

Built for [make.fun](https://make.fun/?ref=dfkzjsa3) — enter the Cutest Cat
Photo Contest with referral code `dfkzjsa3`.
