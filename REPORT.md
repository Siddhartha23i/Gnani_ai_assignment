# Speech Atlas | Dataset report

[Dashboard](https://speech-atlas.vercel.app/) · [Run locally](README.md#run-locally) · [Languages](#languages) · [Selection rules](#selection-rules) · [Evaluation](#evaluation-and-limits)

Speech Atlas combines speaker diarisation, multilingual transcription and independent validation to curate training data for automatic speech recognition. The pipeline weighs language predictions, acoustic evidence and confidence scores, flagging unresolved disagreements for human review.

## Dataset composition

Use `all-clips/train.jsonl` in `ASR-TRAINING-DATASET.ZIP` for training. The 22 candidates in `all-clips/review-first.jsonl` require human review for language, channel or text integrity concerns.

| Stage | Count | Coverage |
|---|---:|---|
| Source audio | 82 recordings | 5 h 30 min 27 s |
| Initial segmentation | 5,585 clips | 81 recordings yielded playable clips |
| Review archive | 5,632 entries | Includes 47 rebuilt utterances that overlap earlier cuts |
| Candidates | 973 clips | 1 h 07 min 32 s across 36 recordings |
| Training manifest | **951 clips** | **1 h 06 min 02 s** |

The review archive includes overlapping cuts. Summed channel durations can exceed elapsed recording time.

<a name="languages"></a>

<details>
<summary><strong>Language distribution</strong></summary>

| Language | Training | Flagged | Candidates |
|---|---:|---:|---:|
| Kannada | 438 | 3 | 441 |
| Bengali | 225 | 4 | 229 |
| Tamil | 158 | 5 | 163 |
| Hindi | 100 | 8 | 108 |
| Gujarati | 30 | 0 | 30 |
| Urdu | 0 | 2 | 2 |
| **Total** | **951** | **22** | **973** |

</details>

## Selection rules

### 1. How are conversations split into speaker turns?

[Segmentation](src/segmentation/) uses Silero VAD to detect speech, pyannote to locate speaker changes and CAM++ embeddings to group turns by speaker. The 16 kHz mono clips retain source offsets. Overlapping voices can still share a channel.

### 2. How is language identified for short utterances?

Whisper Large V3 returns language scores and comparison text in one pass. Short replies can remain unclassified. Nearby turns on the same channel, especially from the same speaker, guide decoding but cannot establish eligibility.

[Optional MMS LID 126](src/language/lid_check.py) checks the audio independently to catch language errors that could produce plausible text in the wrong script.

### 3. Which transcript is retained?

[IndicConformer CTC](src/transcription/indic_primary.py) produces the training transcript in the original script. Selecting the wrong language changes the decoding vocabulary. Whisper text remains available for comparison.

### 4. What qualifies a transcript for training?

We compared IndicConformer with Whisper for 164 candidates. For 809 others, SraVaani TDT provided an independent comparison when Whisper was inconclusive. SraVaani CTC shares the TDT encoder and served only as a diagnostic.

We normalised Unicode, case, spacing and punctuation, then divided character edit distance by the longer text length. Empty outputs failed. The assignment used these limits alongside acoustic and integrity checks.

| Screening pass | Minimum language score | Maximum text difference |
|---|---:|---:|
| Original and strict recheck | 0.85 | 20% |
| Extended recovery | 0.80 | 25% |
| Under two seconds | Parent pass plus context checks | 10% |

Model agreement cannot establish accuracy. Both recognisers can omit or mishear the same word.

### 5. How are incomplete or hallucinated transcripts detected?

[Validation](src/validation/validate.py) flags repetition, implausible character rates, missing words, timing errors and conflicts with detected speech. Repeated text over a brief interval warrants review even with a high language score.

### 6. What happens when validation signals disagree?

A close text match cannot resolve speaker or language conflicts. The [recovery passes](src/recovery/) rechecked uncertain clips. Unresolved cases stayed out of training.

- **Short turns.** Recovery required at least one second of audio, supporting nearby turns and speaker checks. The tighter 10% limit applied to 155 candidates under two seconds.
- **Boundaries.** Rebuilt utterances retained source samples and required CTC evidence across the joined turns.
- **Disputed speakers.** WeSpeaker ResNet34 checked for competing voices. Confirmation required two references from the same recording and channel, a second match of at least 0.50 and a margin of 0.05 over competing speakers.

### 7. Which metadata accompanies each clip?

Each 16 kHz mono PCM16 WAV record links source offsets, speaker, language and transcript to validation evidence. Use `split` and `default_training` for the final decision. Earlier flags may persist.

<details>
<summary><strong>Metadata field reference</strong></summary>

| Fields | Meaning |
|---|---|
| `file_name`, `clip_sha256` | Path relative to `all-clips` and file checksum |
| `duration`, `sample_rate` | Seconds and Hz |
| `source`, `source_rate`, `source_start`, `source_end` | Original recording, sample rate and offsets in source frames |
| `channel`, `speaker_id` | Zero-based channel and speaker ID local to that recording and channel |
| `text`, `language`, `model` | Training transcript, language and recogniser |
| `validator`, `validator_text` | Comparison model and its transcript |
| `independent_difference`, `validator_threshold` | Measured difference and allowed maximum |
| `training_tier`, `needs_review`, `human_verified` | Selection group and review status |

Whisper word times apply only to the Whisper transcript.

</details>

<a name="scaling-beyond-the-assignment"></a>

## Scalability and Large-Scale Processing

**Implemented**

- The [runner](src/pipeline.py) isolates local batches in separate run directories. It checks clip IDs and audio hashes before reusing compatible predictions.
- [Local transcription](src/transcription/transcribe.py) caches individual predictions. The [full Colab job](scripts/colab/package_full.py) saves checkpoints so interrupted processing can resume.
- The [submission verifier](scripts/release/verify_submission.py) checks for duplicate clips and detects shared recordings or audio hashes across training and evaluation.

**Proposed for several thousand hours**

- Process recordings in parallel, keeping each recording on one worker to preserve speaker identities and neighbouring language context.
- Separate CPU decoding and segmentation from GPU inference. Batch clips of similar lengths to reduce padding.
- Key shared caches by audio hash, model revision and configuration. Record completed batches so workers can retry only failed batches.
- Reserve evaluation recordings before distributing work. Check source and clip hashes across batches before merging manifests to prevent duplication and leakage.
- Prioritise clips with conflicting language, speaker or transcript evidence for human review.

Throughput at this scale remains unbenchmarked. Exact [historical reconstruction](docs/reproducibility.md#historical-reconstruction) requires private recordings, saved predictions and intermediate artefacts.

## Evaluation and limits

Of 204 reserved clips from 10 recordings, 30 passed and 174 were flagged. The **automated acceptance rate was 14.7%**. No recording or clip hash overlapped the training candidates.

- All 30 accepted clips were labelled Gujarati. Of these, 29 came from one recording.
- The evaluation split changed during development. Speaker identities across recordings are unknown, limiting conclusions about generalisation.
- Human-reference word error rate (WER) and character error rate (CER) remain unmeasured.

<details>
<summary><strong>Why were 174 clips flagged?</strong></summary>

92 had one flag and 82 had several. Only 14 failed solely because they were shorter than one second.

| Most frequent flags | Clips |
|---|---:|
| Under one second | 64 |
| Low transcript confidence | 39 |
| Low word confidence | 37 |
| Text integrity issues | 36 |

</details>

<details>
<summary><strong>Fresh audio experiments</strong></summary>

Synthetic Hindi and Tamil produced three speech clips. All went to review for uncertain language. Silence produced no training clip.

A separate export check used two previously selected Hindi and Tamil clips with added silence. Both exported with matching normalised IndicConformer and Whisper text.

</details>
