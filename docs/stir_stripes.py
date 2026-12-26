"""Makes stir_stripes.png: one STIR scan of a synthetic leg, simulated twice. Only the inversion pulse differs.

    pip install numpy matplotlib
    python stir_stripes.py

A Bloch simulation of every spin in a flat slice, through a turbo spin echo with 8 echoes per shot. The inversion is
played sample by sample; the 90 and 180 degree pulses are ideal. Both images use the same brightness scale, with no
noise. For learning only, not for clinical use.
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "skills/mri-bloch-simulation/scripts"))
from check_inversion import bloch, hard, hyperbolic_secant  # noqa: E402

FOV, N, ETL, SPACING, TR = 0.16, 128, 8, 10e-3, 3.0  # m, pixels, echoes per shot, s, s
READOUT = 4e-3  # s
# T1 and T2 (s), proton density, off-resonance (Hz). Han et al., Proc. ISMRM 11 (2003) 450, knees at 1.5 T.
# The densities are assumptions.
FAT, MUSCLE = (0.288, 0.165, 1.0, -220.0), (1.130, 0.0353, 1.0, 0.0)


def leg(step=0.5e-3):
    """Spins of a leg: fat under the skin, muscle, a bone with fatty marrow. Cortical bone gives no signal."""
    axis = np.arange(-FOV / 2 + step / 2, FOV / 2, step)
    x, y = np.meshgrid(axis, axis)
    r, bone = np.hypot(x / 1.1, y), np.hypot(x - 0.012, y + 0.008)
    return {
        "fat": (FAT, x[((r > 0.050) & (r < 0.062)) | (bone < 0.012)], y[((r > 0.050) & (r < 0.062)) | (bone < 0.012)]),
        "muscle": (MUSCLE, x[(r <= 0.050) & (bone > 0.017)], y[(r <= 0.050) & (bone > 0.017)]),
    }


def null_time(t1):
    return t1 * np.log(2 / (1 + np.exp(-(TR - ETL * SPACING) / t1)))


def scan(inversion, duration):
    """k-space [line, sample] of the leg."""
    wave, dt = inversion
    ti = null_time(FAT[0])
    kx = (np.arange(N) - N // 2) / FOV
    order = np.arange(N).reshape(ETL, N // ETL).T  # one band of k-space per echo
    kspace = np.zeros((N, N), complex)
    for (t1, t2, density, off), x, y in leg().values():
        start = 1 - np.exp(-(TR - ti - ETL * SPACING) / t1)  # recovery since the echo train before
        m = bloch(wave, dt, off, t1, t2) - (1 - start) * mz_response(wave, dt, off, t1, t2)
        wait = ti - duration / 2
        across = (m[0] + 1j * m[1]) * np.exp(-wait / t2 - 2j * np.pi * off * wait)
        along = 1 - (1 - m[2]) * np.exp(-wait / t1)
        # A 90 degree pulse about y: x becomes -z, z becomes x, and y stays, so leftover signal joins the echo train.
        after = along + 1j * across.imag
        shape = np.exp(-2j * np.pi * np.outer(kx, x))
        for echo in range(ETL):
            after = np.conj(after)  # a 180 about x flips y, so y changes sign from echo to echo
            time = (echo + 1) * SPACING
            shift = np.exp(-2j * np.pi * off * READOUT * (np.arange(N) - N // 2) / N)
            for line in order[:, echo]:
                spins = np.exp(-2j * np.pi * (line - N // 2) / FOV * y)
                kspace[line] = kspace[line] + density * after * np.exp(-time / t2) * shift * (shape @ spins)
    return kspace


def mz_response(wave, dt, off, t1, t2):
    """What the pulse makes of one unit of Mz, without the recovery that happens during it."""
    b = np.zeros(3)
    full = bloch(wave, dt, off, t1, t2)
    empty = bloch(wave, dt, off, t1, t2, start=b)
    return full - empty


def image(kspace):
    return abs(np.fft.fftshift(np.fft.ifft2(np.fft.ifftshift(kspace))))


def main():
    pulses = {
        "Before: hard pulse, 0.6 ms": (hard(0.6e-3), 0.6e-3),
        "After: adiabatic pulse, 15 ms": (hyperbolic_secant(), 15e-3),
    }
    images = {title: image(scan(*pulse)) for title, pulse in pulses.items()}
    after = images["After: adiabatic pulse, 15 ms"]
    # The same regions in both: fat under the skin, on the left and right, and muscle.
    axis = (np.arange(N) - N // 2) * FOV / N
    x, y = np.meshgrid(axis, axis)
    r = np.hypot(x / 1.1, y)
    fat, muscle = (r > 0.053) & (r < 0.059), (r < 0.045) & (np.hypot(x - 0.012, y + 0.008) > 0.022)
    figure, axes = plt.subplots(1, 2, figsize=(9, 4.9), facecolor="black")
    for ax, (title, shown) in zip(axes, images.items(), strict=True):
        ratio = shown[fat].mean() / shown[muscle].mean()
        print(f"{title}: fat signal {ratio:.0%} of muscle")
        ax.imshow(shown, cmap="gray", vmin=0, vmax=np.percentile(after[muscle], 99) * 1.3, interpolation="bicubic")
        ax.set_title(title, color="white", fontsize=14)
        ax.text(0.5, -0.05, f"Fat signal: {ratio:.0%} of muscle", color="white", ha="center", transform=ax.transAxes)
        ax.axis("off")
    figure.text(0.5, 0.02, "Simulated STIR of a synthetic leg, same brightness scale", color="0.7", ha="center")
    figure.subplots_adjust(left=0.02, right=0.98, top=0.9, bottom=0.12, wspace=0.03)
    figure.savefig(HERE / "stir_stripes.png", dpi=130, facecolor="black")


if __name__ == "__main__":
    main()
