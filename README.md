# Speech Atlas

### Multilingual ASR Dataset Curation Pipeline

**[Live Dashboard ↗](https://speech-atlas.vercel.app/)** · [Technical Report](REPORT.md) · [Reproducibility Guide](docs/reproducibility.md)

Speech Atlas is an end-to-end dataset curation pipeline that converts unlabelled multilingual conversations into speaker-labelled audio segments, automatically validated transcripts and structured metadata for ASR training.

From 82 supplied recordings, the pipeline selected **951 audio–transcript pairs across five languages**, totalling approximately 66 minutes of speech.

## Explore the dataset

Both archives are shared privately with the evaluator.

| Archive | Contents |
|---|---|
| `ASR-TRAINING-DATASET.ZIP` | 951 training samples and 22 additional samples reserved for human review. |
| `Review-all.zip` | Full review collection with audio, transcripts and screening decisions |

On the dashboard, select **Open review ZIP** and choose `Review-all.zip` without extracting it. Audio and transcripts stay in your browser. For training, use `all-clips/train.jsonl` in the training archive.

## Pipeline architecture

![Speech Atlas pipeline with separate paths for training, evaluation, recovery and human review](architecture.svg)

## How training samples are selected

- [Segmentation](src/segmentation/) detects speech and separates speaker turns into 16 kHz mono clips.
- [Language identification](src/language/) combines Whisper predictions, neighbouring turns and optional MMS checks.
- [Transcription](src/transcription/) uses IndicConformer CTC to preserve the original script.
- [Validation](src/validation/) compares IndicConformer transcripts against independent predictions from Whisper or SraVaani and flags repetition, missing speech, timing errors and language conflicts.

Each selected clip retains source timestamps, speaker ID, language and validation evidence. [Assignment-specific recovery](docs/reproducibility.md#historical-reconstruction) runs separately.

## Run locally

Use Python 3.11, PowerShell 7 and the [documented prerequisites](docs/reproducibility.md#fresh-audio).

```powershell
.\run.ps1 "D:\Audio\new-batch" -CheckLanguage
```

The first run prepares the environment and downloads the required models.

## Evaluation

The automated quality filters were evaluated on 204 reserved audio clips. The [technical report](REPORT.md#evaluation-and-limits) documents acceptance rates, rejection reasons and limitations. Transcription accuracy against human references has yet to be measured.
