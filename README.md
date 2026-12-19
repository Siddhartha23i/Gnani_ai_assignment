# Speech Atlas | [Live dashboard](https://speech-atlas.vercel.app/)

Explore the dataset statistics without downloading anything. To listen to clips and compare transcripts, use the private ZIP provided separately.

1. Click **Open review ZIP** and select `Review-all.zip` without extracting it.
2. Choose **Training** and filter by **Default subset** to see the 951 training clips.

Audio and transcripts stay in your browser.

Speech Atlas converts conversational recordings into mono speech clips, Indic transcripts, language labels and auditable filtering decisions. The private assignment release contains 973 candidates. The default training manifest contains 951. Another 22 require review.

## Held-out evaluation

**14.7% automated acceptance rate.** Of 204 clips from 10 recordings, 30 passed and 174 were flagged. Transcription accuracy was not measured.

The most common flags were duration under 1 second (64), low transcript confidence (39), low word confidence (37) and text integrity issues (36). A clip can have multiple flags. [Evaluation details](REPORT.md#evaluation-and-limits)

## Architecture

![Speech Atlas processing, validation and private review architecture](architecture.svg)

**IndicConformer CTC generates the training transcripts.** Whisper Large V3 identifies the language and produces a reference transcript for comparison.

The batch runner follows the top two rows. The recovery passes were used for the assignment release. The Vercel site serves the viewer and aggregate statistics. A reviewer can open a private ZIP in the browser without transferring it to the site.

[Dataset report and evaluation](REPORT.md) · [Batch entry point](pipeline.py) · [Release verifier](verify_submission.py)

## Run a new batch

Use Windows, PowerShell 7, Python 3.11 on PATH, curl.exe and tar.exe. Allow several GB of local space for model weights plus room for decoded audio. From the extracted source directory run

~~~powershell
.\run.ps1 "D:\Audio\new-batch" -CheckLanguage
~~~

Pass a folder, one audio file or a ZIP. The first run creates a virtual environment and downloads the model files. Audio processing is local. CPU is the default. Use -Device cuda only with compatible NVIDIA runtime libraries. Use -Smoke alone for a Tiny integration check that never releases training labels.

The terminal prints a run directory under outputs/runs. Inside it, open explorer/dashboard.html and use explorer/training/metadata.jsonl for Indic labels. The all-clips directory retains review items. The separate silver.zip is the Whisper comparison set. A batch can legitimately yield zero eligible clips. Check outputs/input-map.jsonl for decoding errors. Review language coverage and tune against human examples before moving to a new domain.

The one-command workflow runs the conservative baseline. The historical assignment adds staged SraVaani validation, language and speaker rescoring, and boundary recovery. It used private intermediate artifacts and GPU outputs. A new run does not automatically repeat those experiments or reproduce a fixed clip count. The release can be checked independently with the verifier below.

## Inspect the assignment

Open public/index.html locally and choose Candidates-973.zip or Review-all.zip via **Open review ZIP**. Alternatively extract one ZIP completely and open dashboard.html. Use Training and the tier filter to distinguish the default subset and review queue. Keep Test-204.zip separate. See REPORT.md for policy, counts and limitations.

~~~powershell
python verify_submission.py "D:\path\to\Submission"
.\.venv\Scripts\python.exe -m unittest discover
~~~

The verifier uses only Python 3.11 standard libraries. The tests require project dependencies installed by run.ps1.

## Static viewer

Run python build_static.py to regenerate public/index.html from the two HTML templates. Only public/index.html belongs in the static site. For Vercel use the Other preset, no build command and public as output. The viewer reads user-selected ZIPs locally in a modern browser. It cannot run ASR or upload audio. Keep private datasets, original audio, models, notes and run directories outside the public site and repository.

## Code guide

- pipeline.py and run.ps1 orchestrate the standard workflow.
- curate.py, speech.py, segment.py and verify.py handle ingestion, VAD, speaker turns, segmentation and checks.
- transcribe.py, indic.py, indic_primary.py and lid_check.py generate and route text.
- validate.py, evidence.py, recheck.py and export_dataset.py handle validation and filtering.
- build_explorer.py, explorer.html and landing.html create the offline and browser views.
- The assignment-specific scripts use frozen paths and prior snapshots. freeze973.py packages them only in the original workspace. The portable verifier does not require those paths.

