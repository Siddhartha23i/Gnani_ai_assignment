# Speech Atlas | Dataset report

[Dashboard](https://speech-atlas.vercel.app/) · [Run locally](README.md#run-locally) · [Languages](#languages) · [Selection rules](#selection-rules) · [Evaluation](#evaluation-and-limits)

## Dataset composition

Use **`all-clips/train.jsonl`** in `ASR-TRAINING-DATASET.ZIP` for the 951 selected clips. The other 22 are in `all-clips/review-first.jsonl` because of language uncertainty, conflicting language or channel evidence, or text integrity warnings.

| Stage | Count | Coverage |
|---|---:|---|
| Source audio | 82 recordings | 5 h 30 min 27 s |
| Initial segmentation | 5,585 clips | 81 recordings yielded playable clips |
| Review archive | 5,632 entries | Includes 47 rebuilt utterances that overlap earlier cuts |
| Candidates | 973 clips | 1 h 07 min 32 s across 36 recordings |
| Training manifest | **951 clips** | **1 h 06 min 02 s** |

Training on the full review archive would duplicate some speech. Durations sum across channels, which can share recording time.

## Languages

| Language | Training | Flagged | Candidates |
|---|---:|---:|---:|
| Kannada | 438 | 3 | 441 |
| Bengali | 225 | 4 | 229 |
| Tamil | 158 | 5 | 163 |
| Hindi | 100 | 8 | 108 |
| Gujarati | 30 | 0 | 30 |
| Urdu | 0 | 2 | 2 |
| **Total** | **951** | **22** | **973** |

## Selection rules

### 1. How are conversations split into speaker turns?

[Segmentation](src/segmentation/) uses Silero VAD to locate speech, pyannote to identify speaker changes and CAM++ embeddings to group turns by speaker. The pipeline extracts 16 kHz mono clips and retains their source offsets. Two people can speak on the same channel, so mono extraction alone cannot isolate a voice.

### 2. How is the language identified on short turns?

Whisper Large V3 provides both multilingual language scores and a transcript for comparison in one pass. A short reply may contain too little speech to identify its language. The pipeline can leave the language undetermined and use nearby turns from the same speaker and channel to guide decoding. Context alone cannot approve a clip.

[Optional MMS LID 126](src/language/lid_check.py) classifies the audio separately from Whisper. This helps detect routing errors that could otherwise produce plausible text in the wrong script.

### 3. Which transcript is retained?

[IndicConformer CTC](src/transcription/indic_primary.py) supplies the training text because it decodes supported Indian languages in their original scripts. The language choice determines the vocabulary, so a routing error can affect the entire transcript. Whisper text remains available for comparison.

### 4. What qualifies a transcript for training?

For 164 candidates we compared IndicConformer with Whisper. For 809 others, SraVaani TDT provided a second recogniser when the Whisper comparison was inconclusive. SraVaani CTC shares the TDT encoder and served only as a diagnostic.

We normalised Unicode, case, spacing and punctuation, then divided character edit distance by the longer text length. Empty outputs failed. The assignment used these limits alongside acoustic and integrity checks.

| Screening pass | Minimum language score | Maximum text difference |
|---|---:|---:|
| Original and strict recheck | 0.85 | 20% |
| Extended recovery | 0.80 | 25% |
| Under two seconds | Parent pass plus context checks | 10% |

These scores are screening signals. Two recognisers can omit the same word or agree on an incorrect one. Model agreement cannot establish transcription accuracy.

### 5. How are incomplete or hallucinated transcripts detected?

[Validation](src/validation/validate.py) flags repetition, implausible character rates, missing words, timing anomalies and conflicts between predicted text and detected speech. For example, repeated text over a short speech interval warrants review even if the language score is high.

### 6. What happens when signals disagree?

A close text match cannot resolve a speaker or language conflict. The assignment [recovery passes](src/recovery/) revisited uncertain turns and repeated the checks. The final training manifest excludes 22 candidates with outstanding warnings.

Short-turn recovery required at least one second of audio, supporting nearby turns and speaker checks. The tighter 10% limit applied to 155 candidates under two seconds. Rebuilt utterances retained source samples and required CTC evidence across the joined turns.

For disputed speaker assignments, WeSpeaker ResNet34 supplied a second embedding model to check whether a clip matched another voice on the channel. These checks required two supporting references from the same recording and channel, a second match of at least 0.50 and a margin of 0.05 over competing speakers.

### 7. Which metadata accompanies each clip?

Audio is 16 kHz, 16-bit mono PCM WAV. Use `split` and `default_training` for the final decision. Earlier flags can reflect a previous screening pass.

<details>
<summary>Look up a field</summary>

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

## Scaling beyond the assignment

The runner processes local batches. For larger jobs, keep each recording together so workers retain speaker and language context. Separate CPU decoding from GPU inference. Cache by audio hash, model revision and settings. Retry failed batches independently and check for duplicate clips and shared sources before merging manifests. Thousands of hours remain untested.

See the [reproducibility guide](docs/reproducibility.md) for new batches, archive checks and the private inputs required to reconstruct the assignment.

## Evaluation and limits

Of 204 reserved clips from 10 recordings, 30 passed automated screening. **14.7% is the automated acceptance rate.** The other 174 had at least one flag. No recording or clip hash overlapped the candidates.

All 30 passes were labelled Gujarati, and 29 came from one recording. The evaluation split was revised during development, which limits how well the result predicts performance on unseen recordings. Speaker identities across recordings are unknown. Without human reference transcripts, these results cannot establish word or character error rates.

<details>
<summary>Why were 174 clips flagged?</summary>

92 had one flag and 82 had several. Only 14 failed solely because they were shorter than one second.

| Most frequent flags | Clips |
|---|---:|
| Under one second | 64 |
| Low transcript confidence | 39 |
| Low word confidence | 37 |
| Text integrity issues | 36 |

</details>

<details>
<summary>What happened on fresh audio?</summary>

Synthetic Hindi and Tamil produced three speech clips. All went to review for uncertain language. Silence produced no training clip.

A separate export check used two previously selected Hindi and Tamil clips with added silence. Both exported with matching normalised IndicConformer and Whisper text.

</details>
