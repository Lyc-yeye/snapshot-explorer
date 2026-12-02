# Snapshot Explorer — English guide

Snapshot Explorer is a local desktop client for IllustrisTNG / Illustris, EAGLE and SIMBA. Use the **中文 / English** selector at the upper right to switch languages without clearing loaded data or credentials. The same build supports both languages. `--lang en` starts directly in English.

## Download and start

Get the package for your system from the project's GitHub Releases.

- **Windows x86-64:** unpack the ZIP and run `SnapshotExplorer.exe`.
- **macOS Apple Silicon / Intel:** choose the matching ZIP, unpack it, and move `SnapshotExplorer.app` to Applications. The app is ad-hoc signed for local execution, but is not notarized by Apple. macOS may require you to approve software from this developer using its normal security controls. No Apple signing identity is bundled.
- **Linux x86-64:** unpack the `.tar.gz` and run `./SnapshotExplorer`. A graphical desktop/X11 or XWayland is required; the build targets Ubuntu 22.04 or newer (glibc 2.35+). Keep the included documentation and licenses with the app.

No Python installation is required for packaged builds. macOS packages are tested on macOS 15; other macOS versions are not guaranteed. Chinese fonts are bundled so Chinese labels remain readable on Linux and on English-language systems.

## Accounts and online queries

Enter your **own** TNG API key or EAGLE database username/password in Accounts & queries. TNG keys are available in your registered account's user settings. You can also explicitly load a local private TXT/JSON credential file. No account, password, key or cookie is shipped with this program or saved automatically.

TNG field mode downloads the selected columns for the whole snapshot, one request per distinct native field. It does not fetch every galaxy's details separately. Mass is converted from 10^10 Msun/h to Msun using the official run's h. A six-component mass field may contain extra components even if only stellar mass is selected. The official data service uses signed download URLs; the API-key header is removed before following the explicitly allowed data-host redirect.

Alternatively, use **Server-side plot** to request an image directly. This returns no numerical coordinates; use field mode if you want to overlay observations.

For EAGLE, fetch the official numeric field list, select fields and query a preview or a full snapshot. Previews contain the top N objects by stellar mass and cannot be used as complete number-density samples. Full snapshot mode removes TOP truncation and excludes Spurious objects. The verified HTTPS endpoint is `https://virgodb.cosma.dur.ac.uk:8443/Eagle/`.

Progress is shown at the bottom. Cancel stops further requests and data transfer; an outstanding response may need to finish or time out. Partial results are discarded.

## Import your own observations

Use **Load Excel / CSV / HDF5** for primary data and **Overlay observed Excel / CSV** for one or more comparison datasets. XLSX worksheets are selectable; convert old XLS files to XLSX first. The first row must contain unique, nonempty column names. Calculate and save Excel formulas before importing cached results.

In the overlay dialog, map X, Y, optional lower/upper error columns, a legend-group column and an optional point-label column. Choose a dataset label, color, marker and whether to connect points. Errors must be nonnegative error lengths, not lower/upper coordinates. One error column is treated as a symmetric error in the INPUT coordinates; both bounds are transformed separately when changing coordinates. There are limits of 30 legend groups and 200 individually annotated points.

`examples/observation_overlay_demo.csv` contains synthetic demonstration values, not scientific measurements.

## SFMS, SFRF and stellar mass functions

For SFMS, select stellar mass as X and SFR as Y. Specify whether each input is already log10, the conversion factors to Msun and Msun/yr, the bin width, and the minimum count per bin. An optional fixed log10(sSFR/yr^-1) lower cut is available. No star-forming selection is applied by default. Curves show the median log SFR and the 16–84 percentile population spread, not a confidence interval on the median. Nonpositive values cannot enter logarithmic statistics but remain in original data exports.

SFRF uses the selected Y/SFR field; the stellar mass function uses X/mass. Enter the comoving volume in cMpc³ and bin width in dex, and confirm the full-volume sample. The app rejects known online TOP-N previews for number densities. Counts are normalized as `phi = N / (V * delta_dex)`, with `sqrt(N)/(V * delta_dex)` Poisson-approximation errors. This is not an exact low-count confidence interval. Zero-count bins remain in CSV exports but are not put on logarithmic axes.

Full volume coverage does not establish resolution or observational completeness. The app does not automatically apply 1/Vmax weights, completeness corrections, cosmic variance, IMF conversions, aperture matching or SFR-timescale matching. Verify these choices before scientific use.

## Coordinate conversions for overlays

- SFMS axes contain log10 numerical values. If observations already contain logM/logSFR, choose **as plotted**; for linear physical values choose **linear to log10**.
- SFRF/mass-function X contains log10 values. Y contains LINEAR phi displayed on a log axis. For a log_phi observation column, choose **log10 to linear** for Y.
- For ordinary scatter plots, log X/log Y changes the axis scale only. To overlay already-logged data on original linear quantities, choose **log10 to linear**.

Save PNG/PDF/SVG with the plot toolbar. Export statistics to save binned values plus a source/units/selection/column-mapping JSON file. Credentials are excluded.

## Sources, attribution and development

Official specifications take precedence over the original tool:

- TNG API and units: https://www.tng-project.org/data/docs/api/ and https://www.tng-project.org/data/docs/specifications/
- EAGLE data and current service links: https://astro.dur.ac.uk/ICC/Eagle/database.php and https://virgodb.dur.ac.uk/
- SIMBA: http://simba.roe.ac.uk/ ; CAESAR: https://caesar.readthedocs.io/en/latest/catalog.html

Follow each simulation's current usage and citation requirements. TNG requests Nelson et al. (2019) plus the relevant introductory/supplementary papers; EAGLE requests its simulation and data-release papers; SIMBA requests Davé et al. (2019) and relevant variant papers. No raw simulation database is redistributed in this client. The code license does not replace third-party data rights. This app is not an official simulation-project product.

The original EXE was written manually by **Lyc-yeye**. Subsequent extensions were developed collaboratively with **OpenAI Codex**, which assisted with implementation, public metadata organization, plotting, tests, packaging and documentation. The original hand-written tool is not described as AI-generated. See VALIDATION.md for implementation checks, and the package's third-party notices/licenses for actual bundled dependency versions.
