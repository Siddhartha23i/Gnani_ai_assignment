# Optional Colab jobs

[Run locally](../../README.md#run-locally) for new recordings. These optional jobs use historical manifests and clips under `outputs/` at the repository root. Run the commands below from that root with the project environment active.

## Prepare a job

The packagers read [transcription](../../src/transcription/) and [validation](../../src/validation/) code from the repository. Keep the Python files at the ZIP root when transferring a job. The notebooks run without the full repository.

Use the [sanitised pilot template](../../notebooks/compare_gpu.ipynb) for Whisper. The full, short and Indic packagers reuse its four cells. Run a separate copy in Colab so outputs stay out of the tracked template.

| Command | Required local inputs | Output |
|---|---|---|
| `python -m scripts.colab.package_pilot` | `outputs/speech/segments.jsonl` and clips | `pilot-input.zip` and `expected-hashes.json` |
| `python -m scripts.colab.package_full` | Same inputs and Large V3 pilot hypotheses | `full-input.zip` and `full_gpu.ipynb` |
| `python -m scripts.colab.package_indic` | Screened Large V3 pilot and clips | `indic-input.zip` and `indic_check.ipynb` |

Archives go to `outputs/asr/` and notebooks to `notebooks/`. The short-turn workflow calls `package_full.prepare(selected)` for `short-input.zip` and `short_gpu.ipynb`. Keep archives private. Transfer them to Colab only with permission, run the matching notebook and bring results back locally. See [pilot comparisons](../../research/README.md) for Whisper and Indic results.

## Import results

Run only the command matching the returned ZIP. Imports update local files. The recovery jobs require the original cohort, MMS configuration, cache directories and matching model and clip hashes.

| Command | Inputs and outputs |
|---|---|
| `python -m scripts.colab.import_full checkpoint.zip` | Combines the pilot and remaining predictions against local clips, then validates `outputs/asr/large-v3/all/`. |
| `python -m scripts.colab.import_lid957 gnani-lid957-results.zip` | Uses submission audit decisions and clip metadata for 957 cases. Writes to `outputs/lid957/`. |
| `python -m scripts.colab.import_recovery gnani-recovery-results.zip` | Matches 580 scores to `gpu-input.jsonl` in `outputs/recovery2040/`. |
| `python -m scripts.colab.import_reserved gnani-reserved-results.zip` | Matches 377 scores to `targets.jsonl` in `outputs/reserved1254/`. |

Each score importer reads `scores.json` and writes `gpu-validation.jsonl` plus missing cache entries in its cohort directory.
