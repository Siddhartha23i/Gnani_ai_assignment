# Speech Atlas | Multilingual ASR dataset curation

## Release 04

82 supplied recordings contain 5 h 30 min 27 s of source audio. The pipeline produced 5,585 playable segments from 81 recordings. The review archive preserves those segments and 47 rebuilt utterances. These 5,632 rows overlap by design. Do not train on the review inventory.

The 973 machine-labelled candidates cover 36 recordings and 1 h 07 min 32 s of audio. Their summed duration is 20.44% of the input recording duration. Different channels can share wall-clock time. This figure describes audio volume, not accuracy.

| Language | Candidates | Default training | Review first |
|---|---:|---:|---:|
| Kannada | 441 | 438 | 3 |
| Bengali | 229 | 225 | 4 |
| Tamil | 163 | 158 | 5 |
| Hindi | 108 | 100 | 8 |
| Gujarati | 30 | 30 | 0 |
| Urdu | 2 | 0 | 2 |
| Total | 973 | 951 | 22 |

Start with all-clips/train.jsonl in Candidates-973.zip. It covers 1 h 06 min 02 s. The 22 records in review-first.jsonl have language uncertainty, language conflict, channel disagreement or a text-integrity warning. Review these separately, including both Urdu clips. The default subset has no outstanding flags from the recorded checks. The checks varied by recovery pass and do not guarantee a correct label.

## How a recording becomes a candidate

1. Inventory files, hash the original bytes, decode supported formats, isolate channels and resample to 16 kHz. Silero VAD locates speech. Pyannote segmentation and speaker embeddings identify turns. Reject ambiguous overlap or insufficient attribution. A mono clip can still contain overlapping voices, so downmixing alone is insufficient.
2. Use Whisper Large V3 language predictions and neighboring turns to route segments. When language evidence is weak, a context hint can produce a draft but cannot certify it. Later passes use independent MMS audio language identification and check the writing system. The language score is a model output, not calibrated accuracy.
3. Decode IndicConformer CTC text in the selected language. Preserve original-script wording. Compare with Whisper for 164 candidates and SraVaani TDT for 809. The SraVaani CTC head is diagnostic because it shares an encoder with TDT. No translations are used.
4. Normalize Unicode, case, whitespace and punctuation while retaining letters, marks and numbers. Divide character edit distance by the longer normalized length. Empty outputs cannot pass. Model agreement can miss a shared error. Screen repetition, unlikely character rate, invalid timestamps, missing words, silence conflicts and uncertain speaker turns.
5. The original and strict recheck passes required language score at least 0.85 and distance at most 0.20. Extended passes used at least 0.80 and at most 0.25. Short-turn recovery allowed at least one second with stronger agreement, supporting nearby turns and speaker checks. The 155 candidates under two seconds use the stricter 0.10 difference ceiling. Rebuilt utterances preserve source samples and require CTC evidence across the component turns.
6. For flagged speakers, compare with other turns from the recording and channel. Selected recovery passes require two supporting references, a second match of at least 0.50 and margin of 0.05 over competing speakers. The final pass uses WeSpeaker ResNet34 to recheck existing speaker assignments. It does not establish identity across recordings.

## Reading the manifest

Every row gives file_name relative to all-clips, text, language, duration in seconds, sample_rate, speaker_id, zero-based channel, source, source_start and source_end in original sample frames, source_rate, clip_sha256, model, validator, validator_text, validator_threshold, independent_difference, training_tier, needs_review and human_verified. The audio is 16-bit mono PCM WAV. Speaker identifiers are local to a recording and channel. Where present, Whisper word times describe Whisper text only. Earlier comparison flags record the original decision and can differ from the later threshold. Use split and default_training for this release.

## Evaluation and limits

| Check | Result |
|---|---|
| Fresh synthetic Hindi, Tamil and silence | Large V3 produced three speech clips. All went to review for uncertain language. Silence produced no training clip. |
| Export check using two previously selected real clips with added silence | The pipeline exported both Hindi and Tamil with matching normalized Indic and Whisper transcripts. This checks the workflow only. |
| Saved decisions on 204 clips from 10 separate recordings | 30 passed and 174 were held. All 30 were labelled Gujarati, 29 from one recording. No source or clip hash overlaps the training candidates. |

Human verification was skipped. These checks show pipeline behavior. They do not establish WER, CER or multilingual accuracy. The test split was revised during development and speaker identities across recordings are unknown.

## Scaling beyond the assignment

The current batch runner is local. For larger workloads, shard by source recording so neighboring turns and speaker labels stay together. Schedule CPU decoding and segmentation separately from GPU transcription. Cache by audio hash, model revision and decoding configuration. Write a manifest per shard and retry failed shards independently. Consolidate by source and clip hashes, enforce held-out source groups and check duplicate timestamps before release. Track accepted duration, abstentions, language balance, review rates and error rates on independently labelled, stratified samples. Recalibrate per language and recording domain. Thousands of hours have not been benchmarked.
