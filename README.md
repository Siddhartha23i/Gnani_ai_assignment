# Speech Atlas | [Live dashboard](https://speech-atlas.vercel.app/)

Speech Atlas turns multilingual conversations into speaker-labelled audio clips and transcripts. From 82 recordings, 951 clips passed screening for training. Another 22 need review.

## Explore the dataset

1. On the dashboard, select **Open review ZIP** and choose `Review-all.zip` without extracting it.
2. Select **Training** and filter by **Default subset** to see the 951 clips.

Audio and transcripts stay in your browser. The training manifest is `all-clips/train.jsonl` in `Candidates-973.zip`.

## Architecture

![Speech Atlas audio processing, validation and local review](architecture.svg)

Whisper Large V3 identifies the language and provides a comparison transcript. IndicConformer CTC generates the training text.

## Run locally

Requires Windows, PowerShell 7, Python 3.11, `curl.exe` and `tar.exe`. Pass an audio file, folder or ZIP.

~~~powershell
.\run.ps1 "D:\Audio\new-batch" -CheckLanguage
~~~

The first run downloads the models. In the printed run directory, open `explorer/dashboard.html` or use `explorer/training/metadata.jsonl`.

This command runs the baseline. The [assignment release](REPORT.md) also used SraVaani, speaker checks and resegmentation in separate recovery passes.

## Held-out evaluation

**14.7% automated acceptance rate** across 204 clips from 10 recordings. 30 passed and 174 were flagged. Transcription accuracy was not measured.

The most common flags were clips under one second (64), low transcript confidence (39), low word confidence (37) and text integrity issues (36). Flags can overlap. [Evaluation details](REPORT.md#evaluation-and-limits)
