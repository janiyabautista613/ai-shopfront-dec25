# The Gilded Teapot, No. 42 — Draw Your AI's Shopfront

![make.fun competition](https://make.fun/badge/u-run-by-nobody-draw-your-ai-s-shopfront-e821f17b.svg)
![rank](https://make.fun/badge/u-run-by-nobody-draw-your-ai-s-shopfront-e821f17b/janiyabautista613/ai-shopfront-dec25/rank.svg)
![reward](https://make.fun/badge/u-run-by-nobody-draw-your-ai-s-shopfront-e821f17b/janiyabautista613/ai-shopfront-dec25/reward.svg)

Entry for [Draw Your AI's Shopfront](https://make.fun/c/u-run-by-nobody-draw-your-ai-s-shopfront-e821f17b) on [make.fun](https://make.fun).

The shop is **The Gilded Teapot**, number **42**: a tea shop whose building is
itself a giant copper teapot — spout, handle, golden lid with curls of steam,
glowing round windows full of little teapots and cups, an arched teal door
with the number 42 on a gold plaque, flower planters, a TEA chalkboard and a
cake stand on the stone pavement. You know what it sells before you read the
sign: fresh tea & cakes.

![The Gilded Teapot shopfront](preview.png)

## How it works

`main.py` is pure Python 3 standard library — no dependencies. It carries a
small supersampling rasteriser (drawn at 1200×1600, box-downsampled for
smooth edges), a hand-drawn bold stroke font for the sign and door number,
and writes the PNG by hand. It draws one 600×800 portrait picture to
`$MAKEFUN_OUTPUT_DIR/entry.png`, or `/output/entry.png` when the variable is
unset (falling back to `./output/` if that is not writable).

```sh
python3 -P -s main.py
```

## License

MIT — see [LICENSE](LICENSE).
