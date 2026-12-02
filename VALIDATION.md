# Validation and official-source audit — 2026-12-02

This records implementation checks, not a scientific comparison or a guarantee that every user has the same access permissions. No account name, password, API key, cookie or signed download URL is recorded here.

## Official specifications take precedence

- [TNG API](https://www.tng-project.org/data/docs/api/): supports server-side catalog plots and one-field-at-a-time catalog subset downloads. The client therefore requests the selected fields, not one detail request per galaxy.
- [TNG field specifications](https://www.tng-project.org/data/docs/specifications/): component 4 of SubhaloMassType is stellar mass; mass units are 10^10 Msun/h; SubhaloSFR is Msun/yr. The public run page supplies the run's own h and box length. TNG SubhaloFlag is used for applicable baryonic runs.
- [EAGLE release page](https://astro.dur.ac.uk/ICC/Eagle/database.php) and [VirgoDB](https://virgodb.dur.ac.uk/): the current HTTPS service linked from VirgoDB is `https://virgodb.cosma.dur.ac.uk:8443/Eagle/`. An older release-page link still names the HTTP service; the client uses the current HTTPS destination.
- EAGLE column choices are obtained from a metadata-only query to the selected official table, rather than assumed from the old EXE. Numeric column types and integer IDs are preserved.
- [SIMBA](http://simba.roe.ac.uk/) and [CAESAR](https://caesar.readthedocs.io/en/latest/catalog.html): the release uses public file directories and native catalog definitions. It is not treated as a TNG-style authenticated REST service.

The original EXE is a functional reference, not the authority for scientific values or units. Native metadata, actual table schemas and the official documentation are used when they differ.

## Live checks with locally supplied credentials

| Check | Result |
|---|---|
| TNG API authentication | Passed |
| TNG bounded object query | Passed |
| TNG query returning no objects | Passed; zero count and empty result list |
| TNG official server plot | Passed; valid PNG |
| TNG100-3 snapshot 99 selected-field download | Passed; 118,820 native rows, 118,613 after SubhaloFlag |
| TNG download redirection | Official HTTPS signed-URL destination confirmed; API-key and auth headers removed before crossing to the data host |
| EAGLE normal login and bounded query | Passed |
| EAGLE no-result query | Passed; zero rows |
| EAGLE invalid test login | Rejected as expected; a fictitious username was used, not a wrong password against a real account |
| EAGLE selected numeric parameters | Passed |
| EAGLE schema | 125 numeric columns available for the tested table, including stellar mass, SFR and Spurious |
| EAGLE RefL0025N0376 snapshot 28 full-data GUI path | Passed; 37,368 non-spurious rows, 15,625 cMpc³ volume, SFMS/SFRF/stellar mass function drawn successfully |

## Automated checks

- Timeout, HTTP failures, invalid authentication, empty results and cancellation.
- Same-origin redirects, allowed signed TNG download redirects, rejection of other domains and removal of credentials at the data-host boundary.
- Batched field alignment, unit conversion and SubhaloFlag filtering; no per-object iteration.
- CSV/HDF5/Excel loading, Excel worksheet selection, text labels and exact integer IDs.
- Known-answer number-density normalization and SFMS percentiles.
- Asymmetric error propagation through log10/linear coordinate changes.
- Real Tk widgets, all chart modes, observation legend groups, PNG export, statistics/source export and packaged-library imports.

GUI QA on real EAGLE data is marked as QA only. No resolution-completeness correction, star-forming population inference or publication claim is implied.
