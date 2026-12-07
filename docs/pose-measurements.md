# Two-view pose measurement

## Baseline audit

In commit `0f3fa3a`, both image entry points validated the photos with
`validate_features` and ran the same pose model again in `process_image`.
A successful pair therefore incurred four calls. Lengths used Euclidean
distance directly on coordinates normalized by separate image dimensions.
Some low-visibility joints were imputed and entered the normalizer and
limb measurements. Front/back values were averaged without checking
whether their measurements agreed.

The old waist proxy was the horizontal difference between the shoulder
and hip midpoints, with a nonzero floor. It gave the same floor to every
centered skeleton regardless of waist size. The NHANES protocol uses a
specific anatomical site and a circumferential tape measurement. The
MediaPipe skeleton does not locate that circumference. The old
height-scaled dimensions, fixed confidence numbers, and physiological
ceiling estimates lacked validation for this input and are no longer
served as scan results. The historical ML training pipeline is retained
outside the application inference path.
[CDC anthropometry procedures](https://wwwn.cdc.gov/nchs/data/nhanes/public/2015/manuals/2016_Anthropometry_Procedures_Manual.pdf#page=52)

## Measurement and sensitivity model

MediaPipe predicts landmark coordinates normalized by image width and
height respectively. Each view runs one inference and maps `(x, y)` to
`(x × width, y × height)`. Coordinates must be finite, in frame, and have
visibility ≥ 0.5. The visibility threshold is an engineering gate.
Visibility is not a positional error model. The denominator for projected
spans and limb lengths is the distance from the shoulder midpoint to the
hip midpoint. This keeps facial landmarks and ankles out of the scale
reference. The shoulder-to-hip ratio uses the hip-joint span directly.
For a limb segment, both sides must support the bilateral mean. Missing
joints leave the corresponding result unavailable.
[MediaPipe Pose documentation](https://github.com/google-ai-edge/mediapipe/blob/master/docs/solutions/pose.md) ·
[BlazePose paper](https://arxiv.org/abs/2006.10204)

For each view, assume every landmark can move within a disk of radius
`r = 0.01 × measured torso span`. A distance between two points can
change by at most `2r` by the triangle inequality. A midpoint can move
by at most `r`, and the mean of bilateral lengths can change by at
most `2r`. For numerator `n` and denominator `d > 2r`, the conservative
range is `[max(0, n − 2r)/(d + 2r), (n + 2r)/(d − 2r)]`. This allows shared
landmarks to move jointly. It may be loose because it bounds numerator
and denominator separately. The analytical calculation adds constant work
per measurement and requires no sampling or extra inference. It applies
uncertainty propagation to a deterministic perturbation budget, with no
probability or calibrated coverage attached to the range.
[JCGM Guide to the Expression of Uncertainty in Measurement](https://www.bipm.org/en/web/guest/publications/guides)

Withhold a ratio if the denominator's lower bound is nonpositive or
either bound differs from the point estimate by more than 25%. For
two usable views, withhold the combined estimate if their absolute
difference exceeds 12% of their mean. For agreeing views, output the
mean and the envelope of both sensitivity ranges. If only one view is
usable, label it explicitly. The constants are engineering settings
exercised by the synthetic tests.

## Bounded evaluation

The benchmark loads the original CV and merge functions from Git and
compares the same synthetic joints. For like-for-like ratios, divide the
legacy shoulder feature by its legacy torso feature, canceling the
original body-height normalization. Ground truth is a 140-pixel shoulder
span divided by a 180-pixel torso span. The 12 clean fixtures vary image
dimensions, aspect ratio through padding, and uniform pose scale.
The noise experiment uses one rectangular canvas and 200 independently
perturbed skeletons with offsets uniform in 1.8-pixel disks (seed 26).

| Metric | Baseline | Revised |
| --- | ---: | ---: |
| Clean shoulder-to-torso mean absolute relative error | 45.83% | < 0.000001% |
| Ratio spread across padding and scale conditions | 1.20988 | < 0.000001 |
| Noisy shoulder-to-torso mean absolute relative error | 20.04% | 0.89% |
| Lower-leg ratio with both ankles marked low-visibility | 11.46% error after imputation | Withheld |
| Inconsistent shoulder-span pairs detected | 0/5 | 5/5 |
| Consistent shoulder-span pairs retained | 5/5 | 5/5 |
| Pose calls for a valid pair | 4 | 2 |
| Median blank-frame pose workload | 190.79 ms | 93.15 ms |

The rectangular noise comparison includes the baseline coordinate bias.
It does not isolate a denoising effect. In all 1,400 synthetic checks,
perturbed measurements fell within the sensitivity ranges derived from
the clean points. The consistency benchmark uses separate sets of five
small and five large shoulder-span changes. Real-world false-rejection
rates were not estimated. The runtime test alternates two- and four-call
workloads on a single 256×256 blank frame, five trials per workload,
after a warm-up. It includes graph creation and inference, excluding
request, database, and planning time. Host was an Apple M5 with macOS
arm64, Python 3.12.16 and MediaPipe 0.10.21.
[Checkpointed benchmark results](pose-benchmark.json)

## Reproduce

Install the backend dependencies from the README plus `httpx` for the
FastAPI test client. Use a Git checkout that contains the baseline
revision. Run these commands from the repository root.

```sh
python -m pip install httpx
cd backend
python -m unittest discover -v
python -m benchmarks.pose_benchmark --output ../docs/pose-benchmark.local.json
```

Pass `--skip-timing` to run the deterministic experiment without real
MediaPipe timing. Each completed stage atomically updates the output.
For the frontend, run `npm ci`, `npm run lint`, and `npm run build` from
`frontend/`.

## Limits

The results validate 2D geometry and the behavior of the quality gates
on controlled data. They do not establish real-world anthropometric
accuracy, visibility calibration, matched identities, or correct pose
orientation. Uniform image scaling and padding preserve the geometry
given corresponding landmark positions. Anisotropic resampling changes
the geometry, and the detector itself can respond differently even to
uniform resizing. Clothing, perspective, foreshortening, pose, and
common bias across the two views can all affect the estimate. The
application does not infer reliable body composition from these images.
