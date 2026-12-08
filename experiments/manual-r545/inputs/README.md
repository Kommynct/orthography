# Exact external rendering inputs

Comparator font binaries are local external inputs to this manual experiment; they are not included in its Git delivery. [MANIFEST.json](MANIFEST.json) pins the eight comparator/label files. Restore those exact bytes before replaying the figures. Matching family names alone are insufficient. Candidate geometry remains editable SVG; these files are existing comparison fonts, not generated candidate fonts.

## Source locations and hashes

Archive paths below are relative to the extracted top-level `R545_validation/` directory from the supplied validation ZIP. Place each file under the same filename in this experiment's `inputs/fonts/`. DejaVu Sans supplies figure labels. Source Serif 4 remains the original variable font; optical-size states are instantiated only as outlines during rendering.

| Filename under `inputs/fonts/` | Source inside supplied archive | SHA-256 |
|---|---|---|
| `LiberationSans-Regular.ttf` | `audit_work/inputs/fonts/LiberationSans-Regular.ttf` | `bade59d822652f76e6941aa87b40a87c13d1cc70db98ededb5011127efafd1d3` |
| `SourceSerif4.ttf` | `audit_work/inputs/fonts/SourceSerif4.ttf` | `97b2d4da6e3cb494b5a1e66ae176914d852ccabef49e0c02c0df25f3e39aca0b` |
| `DejaVuSans.ttf` | `audit_work/inputs/fonts/DejaVuSans.ttf` | `57f73e11f51999432bf7ab22ce55b6f945d5eca1bf824404cfa9ec2e3718c84e` |
| `Elian_Bitmap_Serif.ttf` | `audit_work/competitors/Elian_Bitmap_Serif.ttf` | `e5f5bf58c24f3d55e3dbf976316aded09c9f7e068097189027485f3347ae7cec` |
| `NimbusSansNarrow-Regular.otf` | External installed input; provenance below | `0111cf7c05377c4f1685d37bfa8b3edd2033278122f69e0a9803a8514e352b99` |
| `RobotoCondensed.ttf` | `audit_work/inputs/fonts/RobotoCondensed.ttf` | `dace262afcee68a5276f200d8026c57221735c0118ab5fda8c2c0d3dc409a8d0` |
| `DejaVuSansMono.ttf` | `audit_work/inputs/fonts/DejaVuSansMono.ttf` | `54bf827eb99404e8f430c330ad30f063334f637eba0109b6a18d4f566a8e9dd8` |
| `LiberationSerif-Regular.ttf` | `audit_work/inputs/fonts/LiberationSerif-Regular.ttf` | `9caef765d2e891c10dd73658894f01e660fe0c1c83e0bda7d6edf561d8f623d4` |

The seven archive copies were checked against these hashes during this manual session. Notices for DejaVu, Liberation, Roboto, Source Serif and Elian remain in `inputs/notices/`. Original download/version provenance for the conventional fonts is in the supplied archive's `input/orthography_R545_validation/inputs/`; Elian provenance is under `audit_work/competitors/`.

### Nimbus provenance

This session used the installed URW Base35 file recorded at `/usr/share/fonts/opentype/urw-base35/NimbusSansNarrow-Regular.otf`; its bytes were verified against the pinned hash above. That is a recorded source path, not a required filesystem layout. Supply a matching existing binary at `inputs/fonts/NimbusSansNarrow-Regular.otf` for this manual renderer.

The supplied archive's `input/orthography_R545_validation/inputs/control_manifest.json` marks Nimbus as external and records the same original path/hash. Its accompanying `inputs/README.md` attributes the installed URW Base35 package to [ArtifexSoftware/urw-base35-fonts](https://github.com/ArtifexSoftware/urw-base35-fonts). Copyright and font-exception provenance are in `audit_work/inputs/notices/fonts-urw-base35-copyright.txt` and `input/orthography_R545_validation/inputs/controls/fonts-urw-base35-copyright.txt` inside that archive. The archive's general README mentions an audit font path, but the supplied copy does not contain that Nimbus binary.

An arbitrary current upstream/package build is not assumed hash-identical. If the exact input is unavailable, retain recorded Nimbus evidence and identify replay as incomplete. The older archive's `ORTHOGRAPHY_NIMBUS_FONT` override is not implemented by these manual scripts; their declared local input path applies.

## Case-study punctuation input

Noto Sans is an additional external input for [case reproduction](../case/README.md), separate from the eight-file comparator manifest:

| Preferred local path | Source inside supplied archive | SHA-256 |
|---|---|---|
| `inputs/fonts/NotoSans-Regular.ttf` | `audit_work/inputs/fonts/NotoSans-Regular.ttf` | `89c3c497f618fdaa0b2d1e98fef93582f28c71debd2c4a8cdf41f190ced2909d` |

The case renderer also accepts `case/inputs/fonts/NotoSans-Regular.ttf` when the preferred path is absent. It explicitly checks the hash and gives the root-level file precedence. The archive source was verified; its notice is retained in `case/inputs/notices/fonts-noto-core-copyright.txt`. Automatic approval review rejected the Noto font-binary Git upload in this session. It remains an external input; no upload retry forms part of reproduction.

## Verify and reproduce from the manual experiment root

After restoring inputs, this read-only command checks the eight manifest entries and the case Noto input, using the case renderer's same path precedence. Failure exits nonzero with a one-line message.

```bash
python -c 'import hashlib,json,sys; from pathlib import Path; m=json.loads(Path("inputs/MANIFEST.json").read_text()); n="inputs/fonts/NotoSans-Regular.ttf" if Path("inputs/fonts/NotoSans-Regular.ttf").exists() else "case/inputs/fonts/NotoSans-Regular.ttf"; m[n]="89c3c497f618fdaa0b2d1e98fef93582f28c71debd2c4a8cdf41f190ced2909d"; bad=[p for p,h in m.items() if not Path(p).is_file() or hashlib.sha256(Path(p).read_bytes()).hexdigest()!=h]; sys.exit("Input missing or hash differs: "+", ".join(bad)) if bad else print("Verified eight manifest inputs and case Noto")'
```

Reproduce accepted R550 comparisons with the recorded runtime:

```bash
python tools/compare_controls.py --svg accepted/R550.svg
```

That command rewrites `evidence/comparators/` outputs from the named accepted SVG. Use [case/README.md](../case/README.md) for case-only replays into new directories. Runtime versions are recorded in the main README and output metadata; the case script additionally imports existing `svgpathtools` 1.8.0. No installation, font generation or Git upload is part of these commands.
