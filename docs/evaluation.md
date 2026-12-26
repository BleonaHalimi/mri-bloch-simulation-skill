# How the skill was tested

26 December 2026, with Claude Code, Claude Sonnet 5.6 and Claude Haiku 5.5, PyPulseq 1.5.0 and KomaMRI.

## Method

1. Four ordinary requests without the skill showed which faults agents make. The skill was rewritten around those, and tuned on the same requests. They are not part of the result.
2. Three new tasks, their checks and the exact version of the skill (commit `c650e84`) were fixed, with checksums, before the first run. The requests mention no symptom and no skill.
3. Each task ran twice per model with the skill installed and twice without, in an empty folder: 24 runs. A time limit of 30 minutes applied.
4. Hidden checks played each sequence in KomaMRI, not in the skill's own checker. They cover timing, peak B1, readout centring, phase encoding, fat signal at two TRs, signal against the formula, start-up, and whether impossible settings are refused.

## Result

| Task | Model | With, checks passed | Without, checks passed |
| --- | --- | --- | --- |
| STIR at 3 T (11 checks) | Haiku | 11, 11 | 6, 6 |
| | Sonnet | 11, 11 | 11, 7 |
| Multi-echo gradient echo (9) | Haiku | 9, 9 | 7, 6 |
| | Sonnet | 9, 9 | 9, 9 |
| Fat saturation (12) | Haiku | 12, 12 | 11, 11 |
| | Sonnet | 10, 12 | 12, 12 |

Without the skill, the faults were fat left bright by a hard inversion pulse (3 runs, 13 to 27% of full signal), a readout half a sample off centre (6 runs) and missing start-up shots (2 runs, first line 8 to 9 times as bright as it should be). All of these sequences passed PyPulseq's timing check.

## What to keep in mind

- The author of the skill wrote the tasks and the checks. Two runs per cell are few.
- One check was wrong. It first failed a correct sequence (Haiku, STIR, with the skill, 10 of 11). All eight STIR runs were graded again with a stronger test signal, and no other result changed. Without that correction, Haiku passes everything in 5 of 6 runs with the skill.
- Three runs with the skill reached the time limit. They were graded on the files they had written. One of them is the only run with the skill that failed: fat at 15% at a TR of 300 ms.
- Runs with the skill took 17 minutes on average and runs without it 6, counting the three that were stopped as 30 minutes.

## After the test

The checker was made 28 times faster, with the same signals, and two false alarms were removed. Each task then ran once more per model with the skill. All six runs passed every check and took 6 minutes on average (2.6 to 9.5). This is not new evidence of a benefit, because the changes came from the same three tasks.
