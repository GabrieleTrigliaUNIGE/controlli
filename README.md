# Bode & Nyquist

A Python desktop tool for studying continuous-time transfer functions. Enter the gain, poles, and zeros in factored form to compare exact and asymptotic Bode plots and explore the Nyquist curve around the critical point (−1, 0).

## Run on Ubuntu

Install Python 3, Tkinter, NumPy, and Matplotlib:

```bash
sudo apt update
sudo apt install python3 python3-tk python3-numpy python3-matplotlib
```

Download and extract the source ZIP, or clone the repository:

```bash
git clone https://github.com/GabrieleTrigliaUNIGE/controlli.git
cd controlli
```

From the directory containing the Python files, start the application:

```bash
python3 bode_nyquist_gui.py
```

## Plot a transfer function

Choose **Load example** and then **Generate plots** for a first run. To enter your own system, use the three tabs:

| Tab | Inputs |
| --- | --- |
| Parameters | Gain K, exponent g in sᵍ, and automatic or manual frequency range in rad/s. Use g = −1 for one integrator. |
| Zeros | Numerator factors. Enter a time constant τ in seconds for a first-order factor, or natural frequency ωₙ in rad/s and damping ratio ζ for a second-order factor. |
| Poles | Denominator factors, using the same conventions as zeros. |

For example, to plot **G(s) = 10(1 + s) / [s(1 + 0.3s)(1 + 0.01s)]**, start with an empty form. Set K to 10 and g to −1. Add one real zero with τ = 1 and two real poles with τ = 0.3 and τ = 0.01. Select **Generate plots**.

The Bode window displays magnitude in dB and phase in degrees. The thicker solid orange lines show the asymptotic approximation. The dashed blue lines show the exact response. For a second-order pole pair with negative damping, the asymptotic phase rises: with ωₙ = 1 rad/s and ζ = −0.2, its contribution is +90° at 1 rad/s.

The Nyquist window displays the sampled positive-frequency response and its mirrored branch. For example, G(s) = 1/(1 + s²) has a pole at s = j, so the exact frequency response is undefined at ω = 1 rad/s. When the selected range includes this frequency, Bode marks it and both Nyquist branches have a gap. For poles on the imaginary axis, the plot omits the contour detours required for a full Nyquist stability analysis.

Use the mouse wheel to zoom around the pointer, or choose **Reset view** to restore the initial limits.

## Read the phase margin

For unity negative feedback, enter the open-loop transfer function. Each dot at
0 dB marks a frequency where the **exact** loop magnitude equals one within the
displayed frequency range. The phase legend gives its frequency and signed phase
margin. The vertical segment measures the separation from the nearest odd
multiple of 180°. Near −180°, PM = 180° + phase. A positive margin indicates how
much extra phase lag at that crossover would bring the loop to the critical point.
Use the full Nyquist criterion to assess closed-loop stability for unstable loops
or multiple gain crossovers.

Try K = 2, g = −1 and one real pole with τ = 1 s. The exact curve crosses
0 dB near 1.25 rad/s, with phase near −141.3° and PM near +38.7°.
A missing crossover in a manual range can be checked by widening that range.

## Explore the root locus

Choose **Root Locus** after entering the loop factors. The window samples the finite
roots of **D(s) + K N(s) = 0** for unity negative feedback. The gain from the main
window selects the initial point. Crosses mark open-loop poles, circles mark
open-loop zeros, and dark rings mark the poles at the selected gain.

Move the slider or type a value and press **Enter**. An entry outside the plotted
interval expands the sweep or switches to negative gains. The displayed interval
starts at zero. By default **Show RL and CRL** overlays the direct locus (red, positive gain after monic normalization) and complementary locus (blue, negative normalized gain). The legend gives the corresponding GUI gain signs. Arrowheads show increasing gain magnitude from zero; dashed rays show the asymptotes when there are more poles than zeros. Scroll over a branch to zoom around the pointer or use the zoom buttons. Solid curves follow individual pole branches over the displayed gain interval. A branch passing through infinity is drawn in separate pieces.
Identical numerator and denominator factors entered in the same form cancel in pairs.

For a quick check, use one integrator (g = −1), one real pole with τ = 0.5 s,
and no zeros. This gives K/[s(1 + 0.5s)]. At K = 0 the poles start at 0 and −2.
At K = 0.5 they meet at −1, and at K = 2 they are −1 ± j√3.

## Run the regression tests

From the project directory, run:

```bash
python3 -m unittest discover -v
```

The tests check the phase direction, imaginary-axis poles and zeros, cancellation of identical undamped factors, manual frequency limits, and root-locus calculations. Plot checks run without opening a window. A successful run ends with `OK`.

## Source files

| File | Responsibility |
| --- | --- |
| `bode_nyquist_gui.py` | Application entry point |
| `app.py` | Main window, parameter input, and built-in example |
| `widgets.py` | Pole and zero editors |
| `transfer_function.py` | Frequency response, Bode approximations, and frequency sampling |
| `plots.py` | Bode and Nyquist drawing routines |
| `plot_windows.py` | Plot windows, navigation toolbar, and zoom controls |
| `test_frequency_response.py` | Regression tests for second-order frequency responses and plots |
| `root_locus.py` | Characteristic polynomial and root-locus sampling |
| `root_locus_window.py` | Interactive gain controls and pole display |
| `test_root_locus.py` | Root-locus regression tests |
