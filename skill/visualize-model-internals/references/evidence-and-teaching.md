# Evidence and teaching contract

## Evidence states

Use exactly one state for every displayed artifact:

| State | Meaning | Allowed wording |
|---|---|---|
| `measured` | Direct model, algorithm, pipeline, or experiment output | “实际运行输出”“实测” |
| `derived` | Deterministic transformation of measured data | “由真实张量计算”“二维投影” |
| `schematic` | Explanatory or synthetic content | “结构示意”“合成示例” |
| `unavailable` | Required evidence is missing | “当前无法获得” |

Never downgrade `unavailable` to `schematic` merely to fill a page. Never show schematic values with measured styling.

## Beginner narrative

For every model layer, algorithm iteration, decision, or pipeline stage explain, in order:

1. Input form and shape.
2. Operation in plain language.
3. Output form and shape.
4. What the visual encodes.
5. What cannot be concluded from it.

Prefer concrete relationships over jargon. Define project-specific concepts on first use. For neural models this can include token, vector, logit and attention; for algorithms it can include state, queue, cost, branch, convergence and invariant.

## Interpretation guardrails

- Attention is information routing weight, not an edge map or causal proof.
- Feature dimensions are distributed coordinates; a single dimension rarely has a stable human label.
- PCA/t-SNE/UMAP can distort distance and overlap.
- Higher cosine for one class is insufficient; classification depends on relative scores across all classes and any scale/bias.
- A lower target cosine after an adapter can coexist with a better margin when negative classes are suppressed more strongly.
- Seed variance is part of the result. Never report only the best seed as the reproduced score.
- A subset reproduction validates only its dataset/method/seed/metric scope.
- A visually prominent step is not automatically the performance bottleneck or bug source. Confirm with timing, ablation, assertions, or counterexamples.
