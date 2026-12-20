# Research utilities

Run these optional experiments from the repository root with the [project environment](../docs/reproducibility.md#fresh-audio) activated. They expect existing local files under `outputs/`, outside individual batch directories. Use a working copy of the inputs because reruns can overwrite reports.

## Compare model outputs

In PowerShell 7, extract the Whisper Large V3 pilot and compare it with the Tiny pilot. Both runs must match the speech manifest and clip IDs.

~~~powershell
$target = 'outputs/asr/large-v3/pilot'
Expand-Archive -LiteralPath ./large-v3-results.zip -DestinationPath $target -Force -ErrorAction Stop
python -m src.validation.validate $target --compare outputs/asr/tiny/pilot
if ($LASTEXITCODE) { throw 'Comparison failed' }
~~~

Open `review.html` in the Large V3 pilot folder. Use the following command to compare the screened predictions with IndicConformer.

~~~sh
python -m research.model_comparison.compare_indic
~~~

The command compares the pilot's `screened.jsonl` and `indic.jsonl`. Pass a JSONL file or ZIP containing `indic.jsonl` as an optional argument. Results appear alongside the pilot in `independent.html` and `independent-comparison.jsonl`.

## Compare releases

~~~sh
python -m research.model_comparison.compare_release
~~~

This step requires the original speech clips and manifests, review sample, Large V3 `all/` checkpoint with `checks/`, and the `outputs/dataset/silver/` baseline. It rebuilds `outputs/dataset/silver-v2/` and its ZIP. The short-turn pass reads this baseline. Inspect additions in `outputs/asr/large-v3/rescored/listen-added.html`.
