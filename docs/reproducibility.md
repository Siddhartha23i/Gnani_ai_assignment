# Reproducing Speech Atlas

## Prerequisites

- Python 3.11 with pip and venv
- PowerShell 7
- Git
- curl and tar with bzip2 support
- Internet access and several GB of free space for initial model downloads

## Fresh audio

From the repository root, pass an audio file, folder or ZIP outside the run directory.

```powershell
.\run.ps1 "D:\Audio\new-batch" -CheckLanguage
```

The [runner](../run.ps1) creates `.venv`, installs [pinned dependencies](../requirements-asr.lock) and downloads the required models. Audio processing runs locally.

<a name="reading-a-run"></a>

## Expected outputs

Paths are relative to the run directory printed by the [pipeline](../src/pipeline.py) under `outputs/runs/`.

| Path | Contents |
|---|---|
| `explorer/dashboard.html` | Interactive review |
| `explorer/training/metadata.jsonl` | Selected training samples |
| `outputs/input-map.jsonl` | Input mappings and decoding errors |

## Inspect the release

1. Open the [live dashboard](https://speech-atlas.vercel.app/).
2. Select **Open review ZIP**.
3. Choose `Review-all.zip` without extracting it.
4. Select **Training → Filters → Training tier → Default subset**.

The browser reads the complete review inventory locally. Some entries overlap.

Use `ASR-TRAINING-DATASET.ZIP` for training. Resolve audio paths relative to `all-clips/`.

- `all-clips/train.jsonl` contains 951 selected training samples.
- `all-clips/review-first.jsonl` contains 22 additional samples requiring human review.

## Verify the dataset

Place both ZIPs in the same folder. From the repository root, run the [verifier](../scripts/release/verify_submission.py) with Python 3.11. No models are required.

```powershell
python -m scripts.release.verify_submission "D:\Submission"
```

It checks audio integrity, metadata consistency, duplicate IDs and audio hashes, and separation between training and evaluation recordings.

## Reproducibility limitations

The public repository processes fresh audio. A batch may yield no eligible clips. Reconstructing the assignment exactly requires private recordings, saved inference results and intermediate artefacts.

## Advanced reference

<details>
<summary><strong>Advanced execution options</strong></summary>

- **Device.** CPU is the default. `-Device cuda` requests GPU inference for Whisper and requires compatible NVIDIA libraries. Other stages may still use the CPU.
- **Language checks.** Omit `-CheckLanguage` to skip independent MMS language identification.
- **Smoke mode.** Use `-Smoke` without `-CheckLanguage` to run Whisper Tiny. Open `outputs/asr/tiny/all/final.html` inside the run directory. This mode produces no Indic training set.
- **Full run.** The runner reinstalls dependencies when the lockfile changes. The separate `outputs/dataset/silver.zip` contains Whisper comparison data.
- **Independent batches.** Use a clean checkout. Existing reservations in `outputs/review/sample.jsonl` affect selection. Compatible Large V3 predictions may be reused after clip checks.

**WAV preprocessing only**

For ingestion and segmentation, activate a separate Python 3.11 environment and run these commands in PowerShell. This installation omits ASR and general media decoding.

```powershell
python -m pip install -r requirements.txt
./scripts/setup/setup-models.ps1
```

**Platforms**

Development used Windows and Python 3.11.9. On Linux or macOS, use PowerShell 7 via `pwsh` and make `python3.11` available. Native pipeline execution and wheel availability across platforms remain unverified.

The [Colab pilot](../notebooks/compare_gpu.ipynb) requires a separate GPU runtime with pinned faster-whisper, SoundFile and CUDA libraries. Colab supplies the base environment, so the full dependency set is not locked.

</details>

<a name="historical-reconstruction"></a>

<details>
<summary><strong>Historical reconstruction</strong></summary>

Use a separate workspace. These stages write to fixed paths under `outputs/` and `deliverables/`. Some recovery modules expose functions only.

1. **Audio ingestion and segmentation.** [Ingest](../src/ingestion/) the original WAVs and [segment](../src/segmentation/) each channel. Preserve source bytes, offsets and clip IDs for later joins with `outputs/speech/segments.jsonl`.

2. **Whisper pilot and evaluation reservations.** [Package the pilot](../scripts/colab/README.md), then [compare](../research/README.md) the Large V3 and Tiny predictions for the same clips. The [audit](../evaluation/audit.py) creates a blind review page and `outputs/review/sample.jsonl`.

   ```powershell
   python -m evaluation.audit
   ```

3. **Full transcription.** [Package](../scripts/colab/package_full.py) the remaining clips and [merge](../scripts/colab/import_full.py) the returned checkpoint with the pilot. [IndicConformer](../src/transcription/indic.py) and [speaker checks](../src/validation/recheck.py) support the initial export. [Compare releases](../research/model_comparison/compare_release.py) to build `silver-v2`.

4. **Short utterance recovery.** [Reprocess short turns](../src/recovery/short_utterance_recovery.py) using `silver-v2`, reservations, rescored predictions and private job results. The resulting `v3` and `silver-v3` feed [Indic transcription](../src/transcription/indic_primary.py) and the [review export](../src/export/build_explorer.py).

5. **Language verification.** [Audit candidates](../src/recovery/candidate_audit.py) against WAVs and acoustic evidence to [package the 164-clip baseline](../scripts/release/build_baseline.py). [MMS](../src/language/lid_check.py) and [language checks](../src/recovery/language_flags.py) use saved pilot and context records to flag conflicts.

6. **Independent transcript comparison.** [SraVaani](../src/recovery/sravaani_inference.py) supplies a second transcript. [Validation](../src/recovery/sravaani_validation.py) and [further comparisons](../src/recovery/sravaani_recovery.py) used matching predictions and language evidence to add 75 and 136 candidates respectively.

7. **Language and boundary recovery.** [Revisit language conflicts](../src/recovery/language_recovery.py) using prior decisions and comparisons. [Recheck short or unpaired clips](../src/recovery/candidate_recovery.py) and [rebuild utterances](../src/recovery/boundary_recovery.py) using source audio, speaker evidence and CTC alignments.

8. **Speaker reverification.** The [reserved-set audit](../src/recovery/reserved_set_audit.py) uses source reservations to isolate 204 evaluation clips. [WeSpeaker](../src/recovery/speaker_reverification.py) rechecks disputed assignments against earlier speaker evidence.

9. **Final dataset construction.** The [release builder](../scripts/release/build_release.py) combines the manifests, language warnings, rebuilt audio and reserved test ZIP in `deliverables/Submission/`. Run it only after restoring the required inputs.

   ```powershell
   python -m scripts.release.build_release
   ```

**Missing private inputs**

The repository lacks the original checkpoints and a complete procedure for recreating these files.

- `outputs/language-check/pilot.jsonl` and `outputs/language-check/context.jsonl` supply language evidence.
- `deliverables/Submission-audit/decisions.jsonl` records previous selection decisions.
- `deliverables/gnani-pipeline.zip` is required for baseline packaging.

The [score importers](../scripts/colab/README.md#import-results) also require returned ZIPs and saved selection manifests. The Whisper notebook does not generate those scores.

</details>

<a name="models"></a>

<details>
<summary><strong>Model sources and revisions</strong></summary>

Paths are relative to `models/`. Source links identify pinned revisions or the code that checks file digests. Recovery weights are excluded from Git.

**Speech detection and speaker processing**

| Model and source | Location and acquisition |
|---|---|
| Silero VAD, speech detection · [Sherpa ONNX release assets](../scripts/setup/setup-models.ps1), file digest | `silero_vad.onnx` · Automatic, all runs |
| pyannote 3.0, speaker turns · [Sherpa ONNX](../scripts/setup/setup-models.ps1), archive digest | `sherpa-onnx-pyannote-segmentation-3-0/model.int8.onnx` · Automatic, all runs |
| 3D-Speaker CAM++, speaker embeddings · [VoxCeleb 16 kHz asset](../scripts/setup/setup-models.ps1), file digest | `speaker.onnx` · Automatic, all runs |

**ASR and language identification**

| Model and source | Location and acquisition |
|---|---|
| Whisper Large V3, language and comparison text · [Systran, edaa852](https://huggingface.co/Systran/faster-whisper-large-v3/tree/edaa852ec7e145841d8ffdb056a99866b5f0a478) | `large-v3/` · Automatic on demand, full run |
| Whisper Tiny, smoke and pilot comparison · [Systran, d90ca5f](https://huggingface.co/Systran/faster-whisper-tiny/tree/d90ca5fe260221311c53c58e660288d3deb8d356) | `tiny/` · Automatic with `-Smoke` |
| IndicConformer CTC, original-script transcripts · [manasdutta04, 93912cb](https://huggingface.co/manasdutta04/indic-conformer-600m-multilingual-onnx/tree/93912cbd2a0e7e82a695763ca54edb18c3ece917) | `indic/` · Automatic, full run |
| MMS LID 126, independent language checks · [Xenova, 0a867d6](https://huggingface.co/Xenova/mms-lid-126/tree/0a867d6b271b76c068b2ce43f7ecebb76c58205d) | `lid/` · Automatic with `-CheckLanguage` |

**Optional recovery models**

| Model and source | Location and acquisition |
|---|---|
| SraVaani TDT–CTC, transcript comparison · [Archive digest](../src/recovery/sravaani_inference.py), no download URL recorded | `sravaani/release.zip` · Manual, recovery only. Uses SentencePiece 0.2.1 |
| WeSpeaker ResNet34 LM, speaker recheck · [File digest](../src/recovery/speaker_reverification.py), no download URL recorded | `alt34.onnx` · Manual, recovery only |

</details>

<a name="evaluation-commands"></a>

<details>
<summary><strong>Evaluation commands</strong></summary>

Replay the 204 automated decisions using the reserved audit, saved predictions, speaker evidence and original test audio.

```powershell
python -m evaluation.evaluate_holdout
```

The [14.7% acceptance rate](../REPORT.md#evaluation-and-limits) measures automated filtering. To score transcription accuracy separately, supply exported human references for the reserved clips.

```powershell
python -m evaluation.evaluate_holdout holdout-labels.json
```

For the earlier pilot, use its exported references. Add `--held-out` only after freezing the screening rules.

```powershell
python -m evaluation.evaluate labels.json
```

</details>

<a name="local-development"></a>

<details>
<summary><strong>Local development and testing</strong></summary>

Activate the Python 3.11 environment with `requirements-asr.lock` installed. Run each command from the repository root.

```powershell
# Preview the dashboard locally. Stop with Ctrl+C.
python -m dashboard.server

# Rebuild public/index.html after editing templates.
python -m dashboard.build_static

# Run the automated suite.
python -m unittest discover -s tests -t .
```

The [GitHub Actions workflow](../.github/workflows/tests.yml) runs only on manual request.

</details>
