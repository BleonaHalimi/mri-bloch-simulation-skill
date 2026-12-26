# MRI Bloch simulation skill

An agent skill for building MRI pulse sequences with [PyPulseq](https://github.com/pulseq/pypulseq) and simulating them with [KomaMRI](https://github.com/JuliaHealth/KomaMRI.jl) from Python.

![Two simulated STIR images of a synthetic leg. With a hard inversion pulse, fat is bright and ghost rings cross the image. With an adiabatic pulse, fat is dark and the rings are gone.](docs/stir_stripes.png)

The same simulated STIR scan twice, on the same brightness scale. Only the inversion pulse differs: a hard pulse leaves fat signal and ghost rings, and an adiabatic pulse removes them. [`docs/stir_stripes.py`](docs/stir_stripes.py) makes the picture.

| Skill | What it does |
| --- | --- |
| [`mri-bloch-simulation`](skills/mri-bloch-simulation/SKILL.md) | Gives an agent tested sequence parts, and a checker that finds faults PyPulseq's timing check can't see |

A sequence can pass `check_timing()`, give an image, and still be wrong. These faults come from building an MRI protocol learning tool, and coding agents make the same ones:

- a hard inversion pulse that left fat signal, and stripes across the image;
- readout samples half a step off the centre of k-space;
- a gradient echo without start-up shots, whose first lines are several times too bright;
- spoilers that need the right number of spin layers;
- Julia crashes that were not crashes.

For learning and research only, not for clinical use.

## Does it help?

Claude Code wrote three new sequences from ordinary requests that mentioned no problem: a STIR at 3 T, a multi-echo gradient echo and a spin echo with fat saturation. Each was run twice per model, with and without the skill, and KomaMRI graded the result.

| Runs that passed every check | With the skill | Without |
| --- | --- | --- |
| Claude Haiku 5.5 | **6 of 6** | 0 of 6 |
| Claude Sonnet 5.6 | 5 of 6 | 5 of 6 |

- The smaller model gained most. For Sonnet the test shows no clear difference: one run was better with the skill and one was worse.
- In this test, runs with the skill took 17 minutes on average, against 6 without. The checker has since been made 28 times faster, and six further runs with the skill took 6 minutes on average.
- One check wrongly failed a correct sequence made with the skill, and was corrected for both sides. Before that, Haiku had 5 of 6.
- The author of the skill wrote the tasks and the checks, and 12 runs per side are few. [How it was tested](docs/evaluation.md).

## Check a sequence without an agent

`check_sequence.py` is an ordinary Python file that needs only NumPy and PyPulseq:

```python
from check_sequence import check

check(seq, fov=0.16, n=64, dark=(0.288, 0.165, -220.0))  # STIR: T1, T2 and off-resonance of fat
```

```text
ok    timing: passes
FAULT readout centre: sample 32 of the first readouts lies 0.50, 0.50, ... steps from k = 0 (more than 0.15 rings)
FAULT dark tissue, centre line: 10.5% of full signal
```

A check of a 64-line scan takes about a second. The signals agree with KomaMRI within 0.001 for a STIR with a hard and an adiabatic inversion, a spoiled gradient echo and spectral fat saturation (26 December 2026).

## Install

```shell
npx skills add BleonaHalimi/mri-bloch-simulation-skill
```

Or copy `skills/mri-bloch-simulation/` into your agent's skills folder, such as `~/.claude/skills/` for Claude Code.

## Layout

```text
skills/mri-bloch-simulation/
├── SKILL.md                      the steps, and what goes wrong without a warning
├── scripts/building_blocks.py    parts to copy: adiabatic inversion, null TI, centred readout, start-up shots
├── scripts/check_sequence.py     plays any PyPulseq sequence on a few spins and names its faults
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
