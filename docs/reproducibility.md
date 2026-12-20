# Reproducing Speech Atlas

[Process new audio](#fresh-audio) · [Inspect the release](#inspect-the-release) · [Reconstruct the assignment](#historical-reconstruction) · [Model sources](#models)

## Fresh audio

Run from the repository root. Development used Windows, PowerShell 7 and Python 3.11.9. Install Python 3.11 with pip and venv, curl and tar with bzip2 support. Git is used to clone the repository and by the media exclusion test. Allow network access and several GB of disk space for the first run.

~~~powershell
.\run.ps1 "D:\Audio\new-batch" -CheckLanguage
~~~

Pass a single file, directory or ZIP outside the run directory. The [runner](../run.ps1) creates `.venv`, installs [the ASR lockfile](../requirements-asr.lock) on first use or when the lock changes, and obtains the models below. The local pipeline processes audio on the machine running it.

- Omit `-CheckLanguage` to skip the independent MMS check.
- CPU is the default. `-Device cuda` requests GPU Whisper inference and requires compatible NVIDIA libraries. Other stages can still use CPU.
- Use `-Smoke` alone for a Tiny workflow check. Inspect `outputs/asr/tiny/all/final.html` inside the printed run directory. Smoke mode does not produce the Indic training set.
- For WAV ingestion and segmentation alone, activate a separate Python 3.11 environment and run `python -m pip install -r requirements.txt`. Run `./scripts/setup/setup-models.ps1` in PowerShell for the speech models. The lightweight list is a subset of the full lock and omits ASR and general media decoding.

Linux and macOS are intended targets. Use PowerShell 7 via `pwsh` and make `python3.11` available. Native execution and wheel availability on these platforms remain unverified. The [Colab pilot](../notebooks/compare_gpu.ipynb) uses a separate GPU runtime with pinned faster-whisper, SoundFile and CUDA libraries. Colab supplies the base environment. Its full transitive dependency set is not locked.

### Reading a run

[The pipeline](../src/pipeline.py) prints a directory under `outputs/runs/`. Check `outputs/input-map.jsonl` there for decoding failures. Open `explorer/dashboard.html` for local review and read `explorer/training/metadata.jsonl` for selected Indic transcripts. The separate `outputs/dataset/silver.zip` contains Whisper comparison data.

Use a clean checkout for independent processing. If present, historical reservations in `outputs/review/sample.jsonl` affect selection, and compatible Large V3 predictions can be reused after clip checks. A new batch can yield zero accepted clips.

## Inspect the release

No model installation is needed. Download the private archives separately.

1. On the [dashboard](https://speech-atlas.vercel.app/), select **Open review ZIP** and choose `Review-all.zip`. The browser reads it locally. Its 5,632 entries include 47 rebuilt utterances that overlap earlier cuts.
2. Choose **Training → Filters → Training tier → Default subset**. The training archive contains 973 candidates. Use `all-clips/train.jsonl` for the 951 selected records and keep the 22 in `all-clips/review-first.jsonl` separate. Resolve audio paths relative to `all-clips/`.
3. With Python 3.11, run the verifier from the repository root against the folder containing the ZIPs.

~~~sh
python -m scripts.release.verify_submission "path/to/Submission"
~~~

Use `ASR-TRAINING-DATASET.ZIP`. The verifier uses 204 reserved records in `Review-all.zip` and cross-checks `Test-204.zip` when supplied. Training plus the separate test ZIP alone supports only the narrower check. The verifier checks archive consistency and leakage. The [14.7% acceptance rate](../REPORT.md#evaluation-and-limits) describes automated filtering. Human-reference transcription accuracy was not measured.

## Historical reconstruction

The assignment used 82 private recordings and several rounds of inference. The public checkout cannot reproduce the exact release on its own. The stages below follow the order in which their inputs become available. Several recovery modules expose functions without a command-line driver. Use a separate workspace because historical stages write fixed paths under `outputs/` and `deliverables/`.

| Stage | Available implementation and required evidence |
|---|---|
| Inventory and turns | [Ingestion](../src/ingestion/) and [segmentation](../src/segmentation/) use the original WAVs, channels and sample offsets to produce the inventory, speaker evidence, clips and `outputs/speech/segments.jsonl`. Original bytes and clip IDs matter for later joins. |
| Whisper pilot and reservations | [Pilot packaging](../scripts/colab/README.md) and the supplied notebook produce Large V3 results. Compare with the matching Tiny pilot using the [comparison commands](../research/README.md). Run `python -m evaluation.audit` to write the blind review page and `outputs/review/sample.jsonl`. |
| Full transcription | `package_full` excludes pilot clips. `import_full` joins the returned checkpoint to the pilot and validates the combined run. [IndicConformer](../src/transcription/indic.py), [rechecks](../src/validation/recheck.py) and speaker evidence supply the original silver export and the checks used by `research.model_comparison.compare_release` to build `silver-v2`. |
| Short turns and first review | [Short-turn recovery](../src/recovery/short_utterance_recovery.py) needs silver-v2, reservations and rescored predictions. Its prepare and result stages use a private short-job ZIP and produce v3 and silver-v3. [Indic primary](../src/transcription/indic_primary.py) and [explorer export](../src/export/build_explorer.py) build the historical review folder and ZIP. |
| Baseline and language evidence | The [candidate audit](../src/recovery/candidate_audit.py) uses the original review export, WAVs and acoustic evidence. [Baseline packaging](../scripts/release/build_baseline.py) creates the 164-clip baseline. Its final packaging step expects `deliverables/gnani-pipeline.zip`. MMS and [language flags](../src/recovery/language_flags.py) use saved pilot and context inputs to write release warnings. |
| Independent comparison | [SraVaani inference](../src/recovery/sravaani_inference.py), [validation](../src/recovery/sravaani_validation.py) and [remaining disagreements](../src/recovery/sravaani_recovery.py) use the baseline, language evidence and matching predictions. The two additional cohorts contribute 75 and 136 candidates. |
| Language and boundary recovery | [Language recovery](../src/recovery/language_recovery.py) uses submission decisions and prior comparisons. [Candidate recovery](../src/recovery/candidate_recovery.py) revisits short turns, held matches and missing pairs. [Boundary recovery](../src/recovery/boundary_recovery.py) needs source audio, speaker evidence and CTC alignments to rebuild utterances. |
| Reservations and speakers | [Reserved-set audit](../src/recovery/reserved_set_audit.py) uses the historical protected cohort and source reservations to isolate 204 test clips. [Speaker reverification](../src/recovery/speaker_reverification.py) uses WeSpeaker and prior evidence for remaining disputed clips. |
| Release | [Release construction](../scripts/release/build_release.py) reads the cumulative manifests, language warnings, rebuilt audio and reserved test ZIP. With those artefacts restored, run `python -m scripts.release.build_release` and inspect `deliverables/Submission/` as above. |

**Historical gaps.** The repository does not supply the original recordings, remote checkpoints or a complete producer sequence for `outputs/language-check/pilot.jsonl`, `outputs/language-check/context.jsonl`, `deliverables/Submission-audit/decisions.jsonl` or the historical `deliverables/gnani-pipeline.zip`. The [score importers](../scripts/colab/README.md) consume returned cohort ZIPs and saved selection manifests. The included Whisper template does not generate those scores. Restore the original artefacts before replaying dependent stages.

### Evaluation commands

Run `python -m evaluation.evaluate_holdout` with the reserved audit, predictions, speaker evidence and original test audio to replay the 204 screening decisions. A separate labels JSON file is needed to score human references. For the earlier pilot, use `python -m evaluation.evaluate labels.json` with exported references. Add `--held-out` only after freezing the rules.

## Local development

From the repository root with the Python 3.11 environment active and `requirements-asr.lock` installed, use `python -m dashboard.server` for local preview. Run `python -m dashboard.build_static` to rebuild `public/index.html` after editing the templates.

Run the automated suite with `python -m unittest discover -s tests -t .`. The GitHub Actions workflow runs only on manual request.

## Models

Paths below are relative to `models/`. The setup scripts record the exact download URLs and integrity checks. Revision links identify the model snapshot. Manual recovery weights are excluded from Git.

| Model and purpose | Source or pin | Local location | Acquisition |
|---|---|---|---|
| Silero VAD, speech detection | [Sherpa ONNX release assets](../scripts/setup/setup-models.ps1), file digest | `silero_vad.onnx` | Automatic, all runs |
| pyannote 3.0, speaker turns | [Sherpa ONNX](../scripts/setup/setup-models.ps1), archive digest | `sherpa-onnx-pyannote-segmentation-3-0/model.int8.onnx` | Automatic, all runs |
| 3D-Speaker CAM++, speaker embeddings | [VoxCeleb 16 kHz asset](../scripts/setup/setup-models.ps1), file digest | `speaker.onnx` | Automatic, all runs |
| Whisper Large V3, language and comparison text | [Systran, edaa852](https://huggingface.co/Systran/faster-whisper-large-v3/tree/edaa852ec7e145841d8ffdb056a99866b5f0a478) | `large-v3/` | Automatic on demand, full run |
| Whisper Tiny, smoke and pilot comparison | [Systran, d90ca5f](https://huggingface.co/Systran/faster-whisper-tiny/tree/d90ca5fe260221311c53c58e660288d3deb8d356) | `tiny/` | Automatic with `-Smoke` |
| IndicConformer CTC, original-script transcripts | [manasdutta04, 93912cb](https://huggingface.co/manasdutta04/indic-conformer-600m-multilingual-onnx/tree/93912cbd2a0e7e82a695763ca54edb18c3ece917) | `indic/` | Automatic, full run |
| MMS LID 126, independent language checks | [Xenova, 0a867d6](https://huggingface.co/Xenova/mms-lid-126/tree/0a867d6b271b76c068b2ce43f7ecebb76c58205d) | `lid/` | Automatic with `-CheckLanguage` |
| SraVaani TDT–CTC, transcript comparison | [Archive digest](../src/recovery/sravaani_inference.py), no download URL recorded | `sravaani/release.zip` | Manual, recovery only. Uses SentencePiece 0.2.1 |
| WeSpeaker ResNet34 LM, speaker recheck | [File digest](../src/recovery/speaker_reverification.py), no download URL recorded | `alt34.onnx` | Manual, recovery only |
