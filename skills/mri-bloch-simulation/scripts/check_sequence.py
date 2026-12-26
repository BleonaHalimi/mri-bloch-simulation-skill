"""Finds faults in a PyPulseq sequence that its timing check cannot see. Needs numpy and pypulseq, no Julia.

    from check_sequence import check
    check(seq, fov=0.2, n=64, dark=(0.288, 0.165, -220.0))

It plays the sequence on a few spins with the Bloch equations: every RF sample, every gradient. Use it on the final
sequence, with the settings the user will use, and again at the shortest TR.

- `dark`: T1 (s), T2 (s) and off-resonance (Hz) of a tissue that should give no signal, such as fat in STIR.
- `depths`: z of the simulator's spins (m), if it has several through the slice. Leave it out for a flat phantom.
- `expected`: signal per unit of proton density that a formula gives at the centre of k-space, for `tissue`.
"""

from statistics import NormalDist

import numpy as np

GAMMA_HZ_PER_UT = 42.577


def _turns(block, duration):
    """For each axis, a function giving the gradient's area (1/m) from the block's start to a time."""
    result = []
    for axis in ("gx", "gy", "gz"):
        g = getattr(block, axis, None)
        if g is None:
            result.append(np.zeros_like)
            continue
        if g.type == "trap":
            t = np.cumsum([g.delay, g.rise_time, g.flat_time, g.fall_time])
            values = np.array([0, g.amplitude, g.amplitude, 0])
        else:
            t, values = g.delay + np.asarray(g.tt), np.asarray(g.waveform)
        grid = np.linspace(0, duration, 3001)
        wave = np.interp(grid, t, values, left=0, right=0)
        area = np.concatenate([[0], np.cumsum((wave[1:] + wave[:-1]) / 2 * np.diff(grid))])
        result.append(lambda time, grid=grid, area=area: np.interp(time, grid, area))
    return result


def play(seq, positions, t1, t2, off_hz=0.0, step=10e-6):
    """Mean signal of spins at `positions` [spin, xyz] (m), as [readout, sample], with the ADC phase removed."""
    where = np.atleast_2d(np.asarray(positions, float))
    m = np.zeros((len(where), 3))
    m[:, 2] = 1.0
    readouts, blocks = [], {}

    def free(time, phase):
        angle = 2 * np.pi * (off_hz * time + phase)
        across = (m[:, 0] + 1j * m[:, 1]) * np.exp(-1j * angle - time / t2)
        m[:, 0], m[:, 1] = across.real, across.imag
        m[:, 2] = 1 - (1 - m[:, 2]) * np.exp(-time / t1)

    for number in range(1, len(seq.block_events) + 1):
        duration = seq.block_durations[number]
        key = (duration, *seq.block_events[number])
        if key not in blocks:
            block = seq.get_block(number)
            blocks[key] = block, _turns(block, duration)
        block, areas = blocks[key]

        def phase(start, end, areas=areas):
            return sum((area(end) - area(start)) * where[:, i] for i, area in enumerate(areas))

        now = 0.0
        rf, adc = getattr(block, "rf", None), getattr(block, "adc", None)
        if rf is not None:
            free(rf.delay, phase(0.0, rf.delay))
            count = max(25, int(np.ceil(rf.shape_dur / step)))
            dt = rf.shape_dur / count
            times = (np.arange(count) + 0.5) * dt
            wave = np.interp(times, rf.t, rf.signal.real) + 1j * np.interp(times, rf.t, rf.signal.imag)
            # Spins here turn by exp(-i 2 pi f t), as in KomaMRI, so a pulse aimed at f must turn the same way.
            wave = wave * np.exp(1j * (rf.phase_offset - 2 * np.pi * rf.freq_offset * times))
            for sample, time in zip(wave, times, strict=True):
                start = rf.delay + time - dt / 2
                field = np.empty((len(where), 3))
                field[:, 0], field[:, 1] = sample.real, sample.imag
                field[:, 2] = off_hz + phase(start, start + dt) / dt
                angle = np.linalg.norm(field, axis=1, keepdims=True)
                axis = field / np.maximum(angle, 1e-12)
                angle = angle * 2 * np.pi * dt
                along = (axis * m).sum(axis=1, keepdims=True)
                m[:] = m * np.cos(angle) - np.cross(axis, m) * np.sin(angle) + axis * along * (1 - np.cos(angle))
                free_t2, free_t1 = np.exp(-dt / t2), np.exp(-dt / t1)
                m[:, :2] *= free_t2
                m[:, 2] = 1 - (1 - m[:, 2]) * free_t1
            now = rf.delay + rf.shape_dur
        elif adc is not None:
            times = adc.delay + (np.arange(int(adc.num_samples)) + 0.5) * adc.dwell
            samples = []
            for time in times:
                free(time - now, phase(now, time))
                now = time
                samples.append((m[:, 0] + 1j * m[:, 1]).mean())
            receiver = adc.phase_offset - 2 * np.pi * adc.freq_offset * (times - adc.delay)
            readouts.append(np.array(samples) * np.exp(-1j * receiver))
        free(duration - now, phase(now, duration))
    return np.array(readouts)


def check(seq, fov, n, dark=None, tissue=(0.9, 0.05, 0.0), depths=(0.0,), expected=None, peak_ut=20.0):
    """Print one line per check and return the list of faults. An empty list is not proof that all is well."""
    faults, centre = [], n // 2

    def line(name, good, detail):
        print(f"{'ok   ' if good else 'FAULT'} {name}: {detail}")
        if not good:
            faults.append(name)

    fine, errors = seq.check_timing()
    line("timing", fine, "passes" if fine else str(errors[0]))
    pulses = [seq.get_block(i).rf for i in seq.block_events if getattr(seq.get_block(i), "rf", None) is not None]
    peak = max(abs(rf.signal).max() for rf in pulses) / GAMMA_HZ_PER_UT
    line("peak B1", peak <= peak_ut * 1.01, f"{peak:.1f} of {peak_ut:g} microtesla")

    # Where in k-space each sample lies, from the phase between spins one pixel apart. A short T2 leaves one pathway.
    pixel = fov / n
    here, right, up = (play(seq, [p], 1.0, 0.012) for p in ((0, 0, 0), (pixel, 0, 0), (0, pixel, 0)))
    kx = np.angle(right / here)[:, centre] * n / (2 * np.pi)
    first = ", ".join(f"{abs(k):.2f}" for k in kx[:6])
    detail = f"sample {centre} of the first readouts lies {first} steps from k = 0 (more than 0.15 rings)"
    line("readout centre", np.median(abs(kx)) < 0.15, detail)
    lines = np.angle(up / here)[:, centre] * n / (2 * np.pi)
    middle = int(np.argmin(abs(lines)))
    found = len(set(np.round(lines).astype(int) % n))
    line("phase encoding", found == n, f"{found} different lines of {n}")

    spins, spread = _object(pixel, depths)
    if dark is not None:
        full = np.exp(-_echo_time(seq, middle, n) / dark[1])
        left = abs(play(seq, spins, *dark))
        # A quarter of the lines: leftovers often hide away from the centre and become stripes.
        worst = np.sort(left.max(axis=1))[-max(1, len(left) // 4) :].mean()
        line(
            "dark tissue, centre line",
            left[middle].max() < 0.05 * full,
            f"{left[middle].max() / full:.1%} of full signal",
        )
        line("dark tissue, other lines", worst < 0.05 * full, f"{worst / full:.1%} of full signal")
    else:
        signal = abs(play(seq, spins, *tissue))[:, centre] / spread(lines / n)
        change = signal[0] / signal[-1] - 1
        if not any(rf.use == "refocusing" for rf in pulses):  # an echo train changes from line to line by design
            line("steady from the first line", abs(change) < 0.1, f"first line {change:+.0%} against the last")
        if expected is not None:
            off = signal[middle] / expected - 1
            line("signal against the formula", abs(off) < 0.05, f"{off:+.1%}")
    if faults:
        print(f"{len(faults)} FAULT(S): the image will be wrong. Fix them, or tell the user which ones remain.")
    print("The simulator's own phantom, noise and reconstruction are not checked here.")
    return faults


def _object(pixel, depths, count=600):
    """Spins of a small soft-edged object, and its signal at a phase-encoding line in cycles per pixel.

    The spins have no regular spacing. On any grid, some ordinary spoiler brings neighbours back in phase and looks as if
    it did nothing. The object is narrow along y, so that the outer lines still have signal."""
    normal = np.vectorize(NormalDist().inv_cdf)
    i = np.arange(1, count + 1)
    x, y = normal((0.5 + i / 1.32471796) % 1), 0.35 * normal((0.5 + i / 1.32471796**2) % 1)
    spins = np.column_stack([x * pixel, y * pixel, np.resize(depths, count)])
    return spins, lambda cycles: abs(np.exp(2j * np.pi * np.outer(cycles, y)).mean(axis=1))


def _echo_time(seq, readout, n):
    """Time from the last excitation to the middle of a readout."""
    now, excitation, count = 0.0, 0.0, 0
    for number in range(1, len(seq.block_events) + 1):
        block = seq.get_block(number)
        rf, adc = getattr(block, "rf", None), getattr(block, "adc", None)
        if rf is not None and rf.use == "excitation":
            excitation = now + rf.delay + rf.shape_dur / 2
        if adc is not None:
            if count == readout:
                return now + adc.delay + (n // 2 + 0.5) * adc.dwell - excitation
            count += 1
        now += seq.block_durations[number]
    return 0.0
