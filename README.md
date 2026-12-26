# MRI Bloch simulation skill

An agent skill for building MRI pulse sequences with [PyPulseq](https://github.com/imr-framework/pypulseq) and simulating them with [KomaMRI](https://github.com/JuliaHealth/KomaMRI.jl) from Python.

![Two simulated STIR images of a synthetic leg. With a hard inversion pulse, fat is bright and ghost rings cross the image. With an adiabatic pulse, fat is dark and the rings are gone.](docs/stir_stripes.png)

The same simulated STIR scan twice, on the same brightness scale. Only the inversion pulse differs: a hard pulse leaves fat signal and ghost rings, and an adiabatic pulse removes them. [`docs/stir_stripes.py`](docs/stir_stripes.py) makes the picture.

| Skill | What it does |
| --- | --- |
| [`mri-bloch-simulation`](skills/mri-bloch-simulation/SKILL.md) | Plans, builds and checks sequences, and finds the cause of ringing, stripes, bright fat and spoilers that do nothing |

It comes from building an MRI protocol learning tool, and covers problems that project had to solve:

- a hard inversion pulse that left fat signal, and stripes across the image;
- readout samples half a step off the centre of k-space;
- spoilers that need the right number of spin layers;
- Julia crashes that were not crashes.

For learning and research only, not for clinical use.

## Install

```shell
npx skills add BleonaHalimi/mri-bloch-simulation-skill
```

Or copy `skills/mri-bloch-simulation/` into your agent's skills folder, such as `~/.claude/skills/` for Claude Code.

## Layout

```text
skills/mri-bloch-simulation/
├── SKILL.md                      the order of work, symptoms and causes
├── references/formulas.md        null TI, steady state, SNR and fat shift
├── scripts/check_inversion.py    hard against adiabatic inversion, and spoiler layers
└── scripts/single_spin_check.py  one spin through PyPulseq and KomaMRI, against theory
```

## Test

```shell
pip install -r requirements-dev.txt
python -m pytest -q
```

`single_spin_check.py` needs PyPulseq, komamripy and Julia, so the automatic tests don't run it. It was last run by hand on 26 December 2026, with PyPulseq 1.5.0 and komamripy 0.0.15, and matched theory.

## Security

Read any skill before you install it, this one included: an agent follows its text and may run its scripts.

- The code in this repository makes no network requests, reads no credentials and sends no data anywhere.
- `single_spin_check.py` writes a sequence to a temporary folder. The first use of komamripy makes Julia download its packages.
- `tests/test_safety.py` runs on every change, and fails on network libraries, dynamic code, shell commands or hidden text.
- The skill never asks an agent to skip permission prompts or hide what it does.

If you find a security problem, report it privately under this repository's **Security** tab, if that is open, or open an issue without the details.

## Related skills

- [slow-simulator-in-streamlit](https://github.com/BleonaHalimi/slow-simulator-in-streamlit-skill)
- [honest-simulation-results](https://github.com/BleonaHalimi/honest-simulation-results-skill)
- [synthetic-anatomy-and-licences](https://github.com/BleonaHalimi/synthetic-anatomy-and-licences-skill)
- [mri-protocol-advisor](https://github.com/BleonaHalimi/mri-protocol-advisor-skill)

## Licence

MIT. See [LICENSE](LICENSE).
