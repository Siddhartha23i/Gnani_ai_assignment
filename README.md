# Speech Atlas | [Live dashboard](https://speech-atlas.vercel.app/)

Speech Atlas turns multilingual conversations into speaker-labelled audio clips and transcripts. From 82 recordings, 951 clips passed screening for training.

[Language breakdown](REPORT.md#languages) · [Selection rules](REPORT.md#selection-rules) · [Run locally](#run-locally) · [Evaluation](#held-out-evaluation)

## Listen and compare

The dashboard shows aggregate results. To hear a clip and compare transcripts, choose **Open review ZIP** and select `Review-all.zip` without extracting it. Audio and text stay in your browser.

<details>
<summary>Why does Training show 973 clips?</summary>

The archive keeps 22 flagged clips alongside the 951 selected for training. Choose **Training → Default subset** to exclude them. For training code, read `all-clips/train.jsonl` from `ASR-Training-Dataset.zip`.

</details>

## Architecture

[![Speech Atlas pipeline from recording to private review](architecture.svg)](architecture.svg)

IndicConformer CTC writes the transcript in the original script. Whisper Large V3 predicts the language. Whisper or SraVaani supplies a second transcript for comparison.

## Run locally

Install PowerShell 7, Python 3.11 with `venv`, Git, curl and tar with bzip2 support. Run from the repository root with an audio file, folder or ZIP.

**Windows** (PowerShell 7)

~~~powershell
.\run.ps1 "D:\Audio\new-batch" -CheckLanguage
~~~

**Linux and macOS** (Bash or Zsh)

~~~bash
python3.11 --version
pwsh -File ./run.ps1 "$HOME/Audio/new-batch" -CheckLanguage
~~~

On Linux, install the matching Python venv package if needed. On macOS, use a native Python build for your Mac. The Linux and macOS commands require compatible wheels for the [pinned dependencies](requirements-asr.lock). Only Windows has been tested locally.

The first run downloads the models. The [batch runner](pipeline.py) runs the baseline. The assignment also used [separate recovery passes](REPORT.md#selection-rules).

<details>
<summary>Where do I find the results?</summary>

Open the run directory printed in the terminal.

| File | Use |
|---|---|
| `explorer/dashboard.html` | Listen to clips and inspect decisions |
| `explorer/training/metadata.jsonl` | Read selected Indic transcripts and metadata |
| `outputs/input-map.jsonl` | Check for input decoding errors |

</details>

## Automated tests

After setup, run the suite from the repository root. The silence detection test skips if the Silero model is missing.

| Platform | Command |
|---|---|
| Windows | `.\.venv\Scripts\python.exe -m unittest discover` |
| Linux and macOS | `.venv/bin/python -m unittest discover` |

## Held-out evaluation

**14.7% automated acceptance rate.** Of 204 clips from 10 recordings, 30 passed and 174 were flagged. Transcription accuracy was not measured.

The most common flags were duration under one second (64), low transcript confidence (39), low word confidence (37) and text integrity issues (36). Flags overlap. [See the evaluation and its limits](REPORT.md#evaluation-and-limits).
