# Keep the SysIDE 0.8.4 pin

The [2 January follow-up](20270102-reader-outputs.md) resolves the five output conflicts without a rename. The reader pin remains in place.

On 1 January 2027, SysIDE 0.11.0 produced identical files for seven dc3 inputs but rejected five models the generator previously accepted. Keep the pinned reader and its standard library together. A pin change requires a model migration and new snapshot evidence.

## What changed

The [per-root comparison](20270101-parser-trial.json) covers 30 source trees. A successful build here includes any generated manual stubs. This compares package contents before manual work, without running those stubs.

| Inputs | 0.8.4 builds | 0.11.0 builds | Observation |
|---|---:|---:|---|
| 22 source directories with saved graphs | 19 | 14 | The 14 common packages match. Three refusals match. Five outputs shadow a library name. |
| dc3 model and six experiments | 7 | 7 | All 822 files match, including 320 for the facility. |
| Full fusion-tea model tree | 0 | 0 | Both refuse the same ambiguous compressor temperature name. |

All five new refusals name the inherited `Performances::Evaluation::result`. In isolated copies of attr_expr_probe, d38_caret, quoted_owner_formula, sample_model and unresolvable_attr_probe, replacing the whole word `result` with `computed_value` in the SysML sources restored generation. Each renamed model produced identical files across versions. The rename changes the output API relative to its original. Existing readers need a coordinated migration.

The full fusion-tea refusal is SI_RENDERING_COLLISION on `compressor_2.temperature_out` in designs/aries_cs_transfer/nominal_brayton.sysml at line 60. The smaller generator fixture named fusion_tea builds. Treat the two results separately.

## How to repeat

Use sysml-codegen 7f9888be, dc3 8009680 and fusion-tea 3c90c5f53. Use separate Python processes and a disposable checkout for each parser. The production digest guard should reject the new library. For the candidate experiment only, match the version and digest constants in src/sysml_codegen/extraction/source_manifest.py to the loaded candidate library. Both versions read 94 standard documents. Their respective SHA-256 digests are

- 0.8.4 `ada7a0818f72e95f3953e46592bec91026bbd954efda251decc35d4036272f67`
- 0.11.0 `6de07583093202a5f9f11497683fd0d78182180be8e849e5af7af1f63277a3cf`

Use one live input root per call, package name comparison and an empty output path. For each parent of tests/fixtures/*/instance_graph_snapshot.json, load the SysML sources without replaying the snapshot. Include each project's models directory and each dc3 exploration/*/models directory. The hourly_study and service_study sources require the matching build.stage function first to include their dependencies. Both raw directories fail import resolution alone.

```sh
uv run sysml-codegen generate --models "$source" --output "$output" --package-name comparison
```

The measurement used load_source on LiveModels, prepare and emit_package, or the generate CLI for the two staged studies and the rename trials. Compare every relative file name and its SHA-256. The recorded digest hashes the UTF-8 JSON mapping of relative paths to lowercase hex content hashes, using sorted keys, ASCII escapes and no optional whitespace. Identical package trees do not establish interchangeability of snapshots. The parser version, library digest and relationship identifiers need their own replay checks.
